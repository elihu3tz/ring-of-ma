module Main where
import Data.Bits ((.&.), complement)
import Numeric (readHex, showHex)
import Data.Char (toUpper)
import System.Environment (getArgs)
import System.Exit (die)
import Control.Monad (unless)

hexByte :: Int -> String
hexByte n = let s = map toUpper (showHex n "") in replicate (2 - length s) '0' ++ s

hex :: String -> IO Int
hex s = case readHex (if take 2 s == "0x" then drop 2 s else s) of
  [(n,"")] | n >= 0 && n <= 255 -> pure n
  _ -> die "invalid ACK byte"

main :: IO ()
main = do
  args <- getArgs
  case args of
    [observed,required,missing] -> do
      o <- hex observed
      r <- hex required
      m <- hex missing
      unless (r == 248 && r .&. complement o == m) (die "ACK integrity mismatch")
      let v = pi :: Double
          godot = v / 4
          earth = 3 * v / 4
      unless (abs (godot + earth - v) < 1e-12) (die "volume allocation mismatch")
      putStrLn ("Godot=" ++ show godot ++ " Earth=" ++ show earth)
      putStrLn ("Recorded observation: " ++ hexByte o ++ " / " ++ hexByte r ++ "; missing " ++ hexByte m ++ ". DOT decision remains independent.")
      putStrLn "PASS: independent feedback; not FUSE closure"
    _ -> die "expected three ACK bytes"
