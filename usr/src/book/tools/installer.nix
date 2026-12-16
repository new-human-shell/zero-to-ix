# Supply the real mount and umount binaries for the guest.
{ pkgs ? import <nixpkgs> {} }:

let
  cc = pkgs.pkgsCross.musl64.stdenv.cc;
  muslGcc = pkgs.writeShellScriptBin "musl-gcc" ''
    unset CPATH LIBRARY_PATH
    exec ${cc}/bin/${cc.targetPrefix}gcc "$@"
  '';
in
pkgs.buildEnv {
  name = "ix-installer-tools";
  paths = with pkgs; [
    muslGcc squashfsTools xorriso
    dash mawk coreutils findutils gnutar util-linux.bin dosfstools e2fsprogs.bin
  ];
  pathsToLink = [ "/bin" ];
  postBuild = ''
    ln -s ${pkgs.pkgsStatic.busybox}/bin/busybox $out/bin/busybox
    mkdir -p $out/etc $out/OVMF
    ln -s ${pkgs.e2fsprogs.out}/etc/mke2fs.conf $out/etc/
    for part in CODE VARS; do
      ln -s ${pkgs.OVMF.fd}/FV/OVMF_$part.fd $out/OVMF/OVMF_''${part}_4M.fd
    done
  '';
}
