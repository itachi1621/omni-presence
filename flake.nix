{
  description = "A Nix flake for omni-presence";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    flake-utils.url = "github:numtide/flake-utils";
  };

  outputs = {
    self,
    nixpkgs,
    flake-utils,
    ...
  }:
    flake-utils.lib.eachDefaultSystem (system: let
      pkgs = import nixpkgs {inherit system;};

      omni-presence-src = pkgs.lib.cleanSource ./.;

      omni-presence-pkg = pkgs.callPackage ./nix/pkgs/omni-presence {
        src = omni-presence-src;
      };
    in {
      packages = {
        omni-presence = omni-presence-pkg;
        default = omni-presence-pkg;
      };

      apps = {
        omni-presence = {
          type = "app";
          program = "${omni-presence-pkg}/bin/omni-presence";
        };
        default = {
          type = "app";
          program = "${omni-presence-pkg}/bin/omni-presence";
        };
      };
    })
    // {
      nixosModules = {
        omni-presence = import ./nix/nixos-modules/omni-presence.nix;
      };
    };
}
