library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
-- Logical cell address, not an HDF5 file offset or physical disk controller.
entity frame_disk is
  port(frame : in natural range 0 to 47;
       basin : in natural range 0 to 1;
       resolution : in natural range 0 to 2;
       x,y : in natural range 0 to 7;
       address : out natural range 0 to 8063;
       valid : out std_logic);
end entity;
architecture rtl of frame_disk is
begin
  process(all)
    variable n,off : natural;
  begin
    case resolution is
      when 0 => n:=2; off:=0;
      when 1 => n:=4; off:=4;
      when 2 => n:=8; off:=20;
    end case;
    address<=0; valid<='0';
    if x<n and y<n then
      address<=frame*168+basin*84+off+y*n+x;
      valid<='1';
    end if;
  end process;
end architecture;
