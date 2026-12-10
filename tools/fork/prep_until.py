# SPDX-License-Identifier: GPL-3.0-or-later
# Prepare a build tree with a checkout's patch stack (tools/build_current.py prepare), optionally stopping before
# one patch: the tree then holds everything before it, ready for a baseline commit and a rebase of that patch.
# Prints the patch that failed to apply, if one does.
#
#   python3 tools/fork/prep_until.py [--checkout DIR] [--tree DIR] [--no-dstar] [PATCH]
import argparse
import subprocess
import sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('--checkout', type=Path, default=Path(__file__).resolve().parents[2],
                help='the repository whose tools/build_current.py and integration/current are used')
ap.add_argument('--tree', type=Path, default=None, help='the build tree (default: <checkout>/build/current)')
ap.add_argument('--no-dstar', action='store_true', help='the variant without D-STAR')
ap.add_argument('patch', nargs='?', help='stop before this patch file name')
args = ap.parse_args()
checkout = args.checkout.resolve()
tree = (args.tree or checkout / 'build/current').resolve()
sys.path.insert(0, str(checkout / 'tools'))
import build_current  # noqa: E402

orig = build_current.run


class Stop(Exception):
	pass


def run(*a, cwd=None):
	if args.patch and a[:2] == ('git', 'apply') and Path(str(a[-1])).name == args.patch:
		raise Stop()
	try:
		orig(*a, cwd=cwd)
	except subprocess.CalledProcessError:
		print('FAILED:', Path(str(a[-1])).name)
		raise


build_current.run = run
# A tree left on a temporary baseline commit (a rebase) goes back to the pin first, as tools/fork/check.sh does
if (tree / '.git').exists():
	subprocess.run(['git', '-C', str(tree), 'reset', '-q', '--hard', build_current.PIN], check=True)
try:
	build_current.prepare(tree, not args.no_dstar)
	print('prepared all')
except Stop:
	print('stopped before', args.patch)
except subprocess.CalledProcessError:
	sys.exit(1)
