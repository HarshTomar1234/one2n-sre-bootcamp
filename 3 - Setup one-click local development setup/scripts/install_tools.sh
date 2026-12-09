#!/usr/bin/env bash
set -euo pipefail

# Run this explicitly before make run when Docker, Compose, or make is missing.
# Installation can request administrator access; it never runs during make run.

install_macos_tools() {
  if ! command -v brew >/dev/null 2>&1; then
    printf 'Install Homebrew from https://brew.sh/ and rerun this script.\n' >&2
    exit 1
  fi

  if ! command -v make >/dev/null 2>&1; then
    brew install make
    printf 'Homebrew provides GNU Make as gmake; use gmake if make is unavailable.\n'
  fi

  if ! command -v curl >/dev/null 2>&1; then
    brew install curl
  fi

  if ! open -Ra Docker >/dev/null 2>&1; then
    brew install --cask docker
  fi
  if ! docker info >/dev/null 2>&1; then
    open -a Docker
    printf 'Wait for Docker Desktop to finish starting, then run make run.\n'
  fi
}

install_ubuntu_tools() {
  sudo apt-get update
  sudo apt-get install -y make ca-certificates curl

  if ! command -v docker >/dev/null 2>&1 || ! docker compose version >/dev/null 2>&1; then
    sudo install -m 0755 -d /etc/apt/keyrings
    sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
    sudo chmod a+r /etc/apt/keyrings/docker.asc

    # Docker's official Ubuntu apt repository and Compose plugin.
    . /etc/os-release
    printf 'Types: deb\nURIs: https://download.docker.com/linux/ubuntu\nSuites: %s\nComponents: stable\nArchitectures: %s\nSigned-By: /etc/apt/keyrings/docker.asc\n' \
      "${UBUNTU_CODENAME:-$VERSION_CODENAME}" "$(dpkg --print-architecture)" \
      | sudo tee /etc/apt/sources.list.d/docker.sources >/dev/null
    sudo apt-get update
    if command -v docker >/dev/null 2>&1; then
      sudo apt-get install -y docker-compose-plugin
    else
      sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
    fi
  fi

  if ! docker info >/dev/null 2>&1; then
    printf 'Docker is installed, but this user cannot reach the daemon.\n' >&2
    printf 'Follow https://docs.docker.com/engine/install/linux-postinstall/ and rerun make run.\n' >&2
  fi
}

case "$(uname -s)" in
  Darwin) install_macos_tools ;;
  Linux)
    . /etc/os-release
    if [ "${ID:-}" != ubuntu ]; then
      printf 'Automatic installation supports Ubuntu only. See https://docs.docker.com/engine/install/\n' >&2
      exit 1
    fi
    install_ubuntu_tools
    ;;
  *)
    printf 'Automatic installation supports macOS and Ubuntu only.\n' >&2
    exit 1
    ;;
esac

printf 'Tool installation step finished. Run make doctor, then make run.\n'
