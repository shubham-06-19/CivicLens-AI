#!/bin/sh
set -eu
. "$(dirname "$0")/common.sh"
prerequisites
configured
compose stop
printf '%s\n' 'Services stopped. Containers, local identity state, database and artifacts are retained.'
