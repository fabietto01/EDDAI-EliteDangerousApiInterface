#!/usr/bin/env bash
set -euo pipefail

objects_dir=$(git rev-parse --git-path objects)

# The object database is bind-mounted, so these changes also affect the host.
find "$objects_dir" -type d ! -writable -print0 |
    xargs -0 -r sudo -A chown -- "$(id -u):$(id -g)"
find "$objects_dir" -type d ! -writable -print0 |
    xargs -0 -r sudo -A chmod -- u+rwx
