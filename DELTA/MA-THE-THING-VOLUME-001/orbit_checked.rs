use std::f64::consts::{PI, TAU};
use std::thread;

const ASTEROID_COUNT: usize = 42;
const MAX_RUNTIMES: usize = 8;

#[derive(Clone, Copy, Debug, Default)]
struct Complex {
    re: f64,
    im: f64,
}

impl Complex {
    fn exp(self) -> Self {
        let magnitude = self.re.exp();
        let angle = (self.im + PI).rem_euclid(TAU) - PI;
        let x = angle / 256.0;

        let mut result = Self { re: 1.0, im: 0.0 };
        let mut term = result;

        for k in 1..20 {
            let n = k as f64;

            term = Self {
                re: -term.im * x / n,
                im: term.re * x / n,
            };

            result.re += term.re;
            result.im += term.im;
        }

        for _ in 0..8 {
            result = Self {
                re: result.re * result.re
                    - result.im * result.im,
                im: 2.0 * result.re * result.im,
            };
        }

        Self {
            re: magnitude * result.re,
            im: magnitude * result.im,
        }
    }

    fn phase(theta: f64) -> Self {
        Self {
            re: 0.0,
            im: theta,
        }
        .exp()
    }

    fn log_radius(self) -> f64 {
        self.re.hypot(self.im).ln()
    }
}

#[derive(Clone, Copy, Debug, Default)]
struct Vec3 {
    x: f64,
    y: f64,
    z: f64,
}

impl Vec3 {
    fn finite(self) -> bool {
        self.x.is_finite()
            && self.y.is_finite()
            && self.z.is_finite()
    }

    fn magnitude(self) -> f64 {
        self.x.hypot(self.y).hypot(self.z)
    }

    fn sub(self, other: Self) -> Self {
        Self {
            x: self.x - other.x,
            y: self.y - other.y,
            z: self.z - other.z,
        }
    }
}

// Godot-compatible C data layout.
// Ignore affects observations, not compiler errors.

#[repr(C)]
#[derive(Clone, Copy, Debug, Default)]
struct GodotModel {
    id: u32,
    x: f64,
    y: f64,
    z: f64,
    ignore: u8,
}

#[repr(u8)]
#[derive(Clone, Copy, Debug, PartialEq, Default)]
enum ErrorStatus {
    #[default]
    Valid,
    GodotIgnored,
    InvalidCoordinate,
    InvalidOrbit,
    UndefinedAngle,
    NonConvergent,
    ModelMismatch,
    MissingObservation,
}

#[derive(Clone, Copy, Debug, Default)]
struct ArcState {
    phase: f64,
    hemisphere: u8,
    runtime: usize,
    remainder: f64,
    reconstruction_error: f64,
    exponential_error: f64,
}

impl ArcState {
    fn restore(self) -> f64 {
        self.phase + self.hemisphere as f64 * PI
    }
}

#[derive(Clone, Copy, Debug)]
struct Asteroid {
    id: u32,
    name: &'static str,
    a: f64,
    e: f64,
    inclination: f64,
    node: f64,
    perihelion: f64,
    mean_anomaly: f64,
    epoch: f64,
    ignore: bool,
}

impl Asteroid {
    fn valid(self) -> bool {
        [
            self.a,
            self.e,
            self.inclination,
            self.node,
            self.perihelion,
            self.mean_anomaly,
            self.epoch,
        ]
        .iter()
        .all(|x| x.is_finite())
            && self.a > 0.0
            && self.e >= 0.0
            && self.e < 1.0
    }

    fn position(self, jd: f64) -> Result<Vec3, ErrorStatus> {
        if !self.valid() || !jd.is_finite() {
            return Err(ErrorStatus::InvalidOrbit);
        }

        // Mean motion using exp/log.
        let n = 0.01720209895 * (-1.5 * self.a.ln()).exp();

        let raw_m = self.mean_anomaly + n * (jd - self.epoch);

        if !raw_m.is_finite() {
            return Err(ErrorStatus::InvalidOrbit);
        }

        let m = raw_m.rem_euclid(TAU);

        let mut eccentric = if self.e < 0.8 { m } else { PI };
        let mut converged = false;

        for _ in 0..100 {
            let q = Complex::phase(eccentric);
            let denominator = 1.0 - self.e * q.re;

            if denominator.abs() < 1e-15 {
                return Err(ErrorStatus::InvalidOrbit);
            }

            let delta =
                (eccentric - self.e * q.im - m) / denominator;

            eccentric -= delta;

            if !eccentric.is_finite() {
                return Err(ErrorStatus::InvalidOrbit);
            }

            if delta.abs() < 1e-12 {
                converged = true;
                break;
            }
        }

        if !converged {
            return Err(ErrorStatus::NonConvergent);
        }

        let q = Complex::phase(eccentric);

        let xp = self.a * (q.re - self.e);

        let yp = self.a
            * (0.5 * (1.0 - self.e * self.e).ln()).exp()
            * q.im;

        let w = Complex::phase(self.perihelion);
        let o = Complex::phase(self.node);
        let i = Complex::phase(self.inclination);

        let u = xp * w.re - yp * w.im;
        let v = xp * w.im + yp * w.re;

        let p = Vec3 {
            x: u * o.re - v * i.re * o.im,
            y: u * o.im + v * i.re * o.re,
            z: v * i.im,
        };

        if p.finite() {
            Ok(p)
        } else {
            Err(ErrorStatus::InvalidCoordinate)
        }
    }

    fn velocity(self, jd: f64) -> Result<Vec3, ErrorStatus> {
        let dt = 0.001;

        let before = self.position(jd - dt)?;
        let after = self.position(jd + dt)?;

        let delta = after.sub(before);

        let v = Vec3 {
            x: delta.x / (2.0 * dt),
            y: delta.y / (2.0 * dt),
            z: delta.z / (2.0 * dt),
        };

        if v.finite() {
            Ok(v)
        } else {
            Err(ErrorStatus::InvalidCoordinate)
        }
    }
}

#[derive(Clone, Copy, Debug, Default)]
struct State {
    id: u32,
    position: Vec3,
    velocity: Vec3,
    arc: ArcState,
    status: ErrorStatus,
    orbit_valid: bool,
    godot_error: Option<f64>,
    squared_error: Option<f64>,
}

#[derive(Debug, Default)]
struct Statistics {
    processed: usize,
    ignored: usize,
    invalid: usize,
    compared: usize,

    remainder_count: usize,
    angular_remainder: f64,

    total_error: f64,
    total_squared_error: f64,
    max_error: f64,
    max_reconstruction_error: f64,
    max_exponential_error: f64,

    runtime_load: [usize; MAX_RUNTIMES],
}

impl Statistics {
    fn rmse(&self) -> Option<f64> {
        if self.compared == 0 {
            return None;
        }

        Some(
            (self.total_squared_error / self.compared as f64)
                .sqrt(),
        )
    }
}

fn normalize_pi(theta: f64, runtimes: usize) -> Result<ArcState, &'static str> {
    if !(6..=8).contains(&runtimes) {
        return Err("Invalid runtime count");
    }

    if !theta.is_finite() {
        return Err("Invalid angle");
    }

    let full = theta.rem_euclid(TAU);
    let phase = full.rem_euclid(PI);
    let width = PI / runtimes as f64;

    let runtime = ((phase / width).floor() as usize)
        .min(runtimes - 1);

    let hemisphere = u8::from(full >= PI);
    let start = runtime as f64 * width;

    let mut arc = ArcState {
        phase,
        hemisphere,
        runtime,
        remainder: phase - start,
        ..Default::default()
    };

    let restored = arc.restore();

    arc.reconstruction_error =
        ((full - restored + PI).rem_euclid(TAU) - PI).abs();

    arc.exponential_error =
        Complex::phase(restored).log_radius().abs();

    Ok(arc)
}

fn calculate(
    asteroid: Asteroid,
    model: Option<GodotModel>,
    jd: f64,
    runtimes: usize,
) -> State {
    let mut result = State {
        id: asteroid.id,
        ..Default::default()
    };

    // Calculate the physical orbit independently of Godot.

    result.position = match asteroid.position(jd) {
        Ok(p) => p,
        Err(e) => {
            result.status = e;
            return result;
        }
    };

    result.velocity = match asteroid.velocity(jd) {
        Ok(v) => v,
        Err(e) => {
            result.status = e;
            return result;
        }
    };

    if result.position.x == 0.0 && result.position.y == 0.0 {
        result.status = ErrorStatus::UndefinedAngle;
        return result;
    }

    let angle = result.position.y.atan2(result.position.x);

    result.arc = match normalize_pi(angle, runtimes) {
        Ok(a) => a,
        Err(_) => {
            result.status = ErrorStatus::UndefinedAngle;
            return result;
        }
    };

    result.orbit_valid = true;

    // Ignore only the observation and preserve the computed orbit.

    if asteroid.ignore {
        result.status = ErrorStatus::GodotIgnored;
        return result;
    }

    let Some(model) = model else {
        result.status = ErrorStatus::MissingObservation;
        return result;
    };

    if model.id != asteroid.id {
        result.status = ErrorStatus::ModelMismatch;
        return result;
    }

    if model.ignore != 0 {
        result.status = ErrorStatus::GodotIgnored;
        return result;
    }

    let observed = Vec3 {
        x: model.x,
        y: model.y,
        z: model.z,
    };

    if !observed.finite() {
        result.status = ErrorStatus::InvalidCoordinate;
        return result;
    }

    let residual = result.position.sub(observed);
    let error = residual.magnitude();
    let squared = error * error;

    if !error.is_finite() || !squared.is_finite() {
        result.status = ErrorStatus::InvalidCoordinate;
        return result;
    }

    result.godot_error = Some(error);
    result.squared_error = Some(squared);

    result
}

fn parallel_calculate(
    asteroids: &[Asteroid],
    models: &[Option<GodotModel>],
    jd: f64,
    runtimes: usize,
) -> Result<Vec<State>, &'static str> {
    if !(6..=8).contains(&runtimes) {
        return Err("Invalid runtime count");
    }

    if asteroids.len() != models.len() {
        return Err("Invalid model length");
    }

    let total = asteroids.len();
    let mut results = vec![State::default(); total];

    thread::scope(|scope| {
        let mut remaining = results.as_mut_slice();

        for runtime in 0..runtimes {
            let start = runtime * total / runtimes;
            let end = (runtime + 1) * total / runtimes;
            let count = end - start;

            let (output, rest) = remaining.split_at_mut(count);
            remaining = rest;

            let input = &asteroids[start..end];
            let observations = &models[start..end];

            scope.spawn(move || {
                for i in 0..count {
                    output[i] = calculate(
                        input[i],
                        observations[i],
                        jd,
                        runtimes,
                    );
                }
            });
        }
    });

    Ok(results)
}

fn statistics(states: &[State]) -> Statistics {
    let mut stats = Statistics::default();

    for state in states {
        stats.processed += 1;

        match state.status {
            ErrorStatus::Valid => {}
            ErrorStatus::GodotIgnored => stats.ignored += 1,
            ErrorStatus::MissingObservation => {}
            _ => stats.invalid += 1,
        }

        if state.orbit_valid {
            stats.runtime_load[state.arc.runtime] += 1;

            stats.angular_remainder += state.arc.remainder;

            if state.arc.remainder.abs() > 1e-12 {
                stats.remainder_count += 1;
            }

            stats.max_reconstruction_error = stats
                .max_reconstruction_error
                .max(state.arc.reconstruction_error);

            stats.max_exponential_error = stats
                .max_exponential_error
                .max(state.arc.exponential_error);
        }

        if let (Some(error), Some(squared)) =
            (state.godot_error, state.squared_error)
        {
            stats.compared += 1;
            stats.total_error += error;
            stats.total_squared_error += squared;
            stats.max_error = stats.max_error.max(error);
        }
    }

    stats
}

fn distance_matrix(
    states: &[State],
) -> Vec<Vec<Option<f64>>> {
    let n = states.len();
    let mut matrix = vec![vec![None; n]; n];

    for i in 0..n {
        for j in i..n {
            if states[i].orbit_valid && states[j].orbit_valid {
                let distance = states[i]
                    .position
                    .sub(states[j].position)
                    .magnitude();

                if distance.is_finite() {
                    matrix[i][j] = Some(distance);
                    matrix[j][i] = Some(distance);
                }
            }
        }
    }

    matrix
}

fn main() {
    let jd = 2_461_373.5;

    let names = [
        "Ceres", "Vesta", "Pallas", "Hygiea",
        "Interamnia", "Europa", "Davida", "Sylvia",
        "Eunomia", "Euphrosyne", "Juno", "Bamberga",
        "Psyche", "Thisbe", "Doris", "Fortuna",
        "Themis", "Amphitrite", "Egeria", "Iris",
        "Elektra", "Hebe", "Eugenia", "Daphne",
        "Metis", "Eleonora", "Nemesis", "Kalliope",
        "Nemausa", "Parthenope", "Flora", "Ino",
        "Adeona", "Melpomene", "Lamberta", "Julia",
        "Kleopatra", "Athamantis", "Victoria",
        "Lutetia", "Ausonia", "Urania",
    ];

    // Synthetic orbital elements.
    // Replace with verified JPL Horizons data.
    // Entry 32 matches ESO: Ino (173), not Io.

    let asteroids: Vec<Asteroid> = (0..ASTEROID_COUNT)
        .map(|i| {
            let k = i as f64;

            Asteroid {
                id: (i + 1) as u32,
                name: names[i],
                a: 2.1 + k * 0.025,
                e: 0.05 + k * 0.003,
                inclination: k * 0.01,
                node: (k * PI / 7.0).rem_euclid(TAU),
                perihelion: (k * PI / 6.0).rem_euclid(TAU),
                mean_anomaly: k * TAU / 42.0,
                epoch: 2_457_400.5,
                ignore: false,
            }
        })
        .collect();

    // Missing observations are not treated as zero error.
    // Godot coordinates must use the same frame, epoch and AU units.

    let mut models = vec![None; ASTEROID_COUNT];

    // Synthetic Godot observation for demonstration.

    models[0] = Some(GodotModel {
        id: 1,
        x: 2.0,
        y: 0.5,
        z: 0.1,
        ignore: 0,
    });

    models[1] = Some(GodotModel {
        id: 2,
        ignore: 1,
        ..Default::default()
    });

    for runtimes in 6..=8 {
        let states = parallel_calculate(
            &asteroids,
            &models,
            jd,
            runtimes,
        )
        .expect("Parallel calculation failed");

        let stats = statistics(&states);
        let matrix = distance_matrix(&states);

        println!("\nRUNTIMES: {}", runtimes);
        println!("ARC WIDTH: {:.12}", PI / runtimes as f64);
        println!("PROCESSED: {}", stats.processed);
        println!("IGNORED: {}", stats.ignored);
        println!("INVALID: {}", stats.invalid);
        println!("COMPARED: {}", stats.compared);
        println!("REMAINDERS: {}", stats.remainder_count);
        println!("ANGULAR REMAINDER: {}", stats.angular_remainder);
        println!("TOTAL ERROR: {}", stats.total_error);
        println!("RMSE: {:?}", stats.rmse());
        println!("MAX ERROR: {}", stats.max_error);
        println!("RECONSTRUCTION ERROR: {}", stats.max_reconstruction_error);
        println!("EXPONENTIAL ERROR: {}", stats.max_exponential_error);
        println!("GEOMETRIC LOAD: {:?}", &stats.runtime_load[..runtimes]);
        println!("DISTANCE MATRIX: {}x{}", matrix.len(), matrix.len());

        for (asteroid, state) in asteroids.iter().zip(states.iter()) {
            let ignore = state.status != ErrorStatus::Valid;

            println!(
                "ID={} NAME={} RUNTIME={} HALF={} PHASE={:.12} \
                 REMAINDER={:.12} IGNORE={} STATUS={:?} ERROR={:?}",
                state.id,
                asteroid.name,
                state.arc.runtime + 1,
                state.arc.hemisphere,
                state.arc.phase,
                state.arc.remainder,
                ignore,
                state.status,
                state.godot_error,
            );
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn opposite_arcs() {
        for n in 6..=8 {
            let a = normalize_pi(0.4, n).unwrap();
            let b = normalize_pi(0.4 + PI, n).unwrap();

            assert_eq!(a.runtime, b.runtime);
            assert_ne!(a.hemisphere, b.hemisphere);
            assert!((a.remainder - b.remainder).abs() < 1e-12);
        }
    }

    #[test]
    fn complex_exp_unit_circle() {
        for k in 0..360 {
            let theta = k as f64 * PI / 180.0;
            let q = Complex::phase(theta);

            assert!(q.log_radius().abs() < 1e-10);
        }
    }

    #[test]
    fn angle_reconstruction() {
        for n in 6..=8 {
            for k in -720..720 {
                let theta = k as f64 * PI / 180.0;
                let arc = normalize_pi(theta, n).unwrap();

                assert!(arc.reconstruction_error < 1e-12);
                assert!(arc.runtime < n);
            }
        }
    }
}

// Standalone Rust, edition 2021.
// No external crates required.
// Godot-compatible data layout, not a complete GDExtension.
// Reviewed derivative: extended independent tests.
#[cfg(test)]
mod stronger_tests {
    use super::*;
    fn body() -> Asteroid {
        Asteroid {id:1,name:"Ceres",a:2.8,e:0.0,inclination:0.0,node:0.0,perihelion:0.0,mean_anomaly:0.0,epoch:2457400.5,ignore:false}
    }
    #[test]
    fn phase_components_not_only_unit_radius() {
        for i in -720..720 {
            let t=i as f64*PI/180.0;let q=Complex::phase(t);
            assert!((q.re-t.cos()).abs()<1e-10);
            assert!((q.im-t.sin()).abs()<1e-10);
        }
    }
    #[test]
    fn orbit_motion_and_analytic_circle() {
        let b=body();let t=b.epoch+100.;let p=b.position(t).unwrap();
        let m=0.01720209895*(-1.5*b.a.ln()).exp()*100.;
        assert!((p.x-b.a*m.cos()).abs()<1e-10);
        assert!((p.y-b.a*m.sin()).abs()<1e-10);
        assert!(b.velocity(t).unwrap().magnitude()>0.001);
        assert!(p.sub(b.position(b.epoch).unwrap()).magnitude()>0.01);
    }
    #[test]
    fn absent_ignored_and_zero_are_distinct() {
        let b=body();let t=b.epoch+100.;let p=b.position(t).unwrap();
        let u=calculate(b,None,t,7);assert!(u.orbit_valid);assert_eq!(u.status,ErrorStatus::MissingObservation);assert!(u.godot_error.is_none());
        let zero=calculate(b,Some(GodotModel{id:1,x:p.x,y:p.y,z:p.z,ignore:0}),t,7);assert_eq!(zero.godot_error,Some(0.0));
        let ignored=calculate(b,Some(GodotModel{id:1,ignore:1,..Default::default()}),t,7);assert!(ignored.orbit_valid);assert_eq!(ignored.status,ErrorStatus::GodotIgnored);assert!(ignored.godot_error.is_none());
        let m=distance_matrix(&[u,ignored]);assert_eq!(m[0][1],Some(0.0));assert_eq!(statistics(&[u,ignored]).rmse(),None);
    }
    #[test]
    fn partition_invariant() {
        let bs:Vec<_>=(0..42).map(|i|Asteroid{id:i+1,mean_anomaly:i as f64/10.,..body()}).collect();
        let models=vec![None;42];let t=body().epoch+100.;
        let a=parallel_calculate(&bs,&models,t,6).unwrap();
        for n in [7,8] {
            let b=parallel_calculate(&bs,&models,t,n).unwrap();
            assert!(a.iter().zip(b.iter()).all(|(x,y)|x.position.sub(y.position).magnitude()<1e-12 && x.orbit_valid==y.orbit_valid));
        }
        let m=distance_matrix(&a);assert_eq!((0..42).map(|i|(i+1..42).filter(|&j|m[i][j].is_some()).count()).sum::<usize>(),861);
    }
}
