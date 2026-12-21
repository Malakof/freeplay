#!/bin/zsh
# samebytes.sh <git ref> <work dir>: build the three boards from <git ref> (a temporary worktree) and from the working
# tree, both as release builds with the same fixed build ID (build.py hashes every source into the ID, so any edit
# would change it), and compare every image and SD module byte for byte. For changes that must not change the code:
# names, comments, headers, dead code the linker drops. The reference build is kept in <work dir>/ref for later runs
# (delete it when <git ref> moves).
set -u
REF=$1 W=${2:a}
TOP=${0:a:h:h:h}
export CFW_RELEASE=1 CFW_BUILD_ID=0x30000001
BOARDS=(playplus-1.3.0 play-1.6.0 play-1.6.0-k66)
build() { # build <tree> <out>
    for b in $BOARDS; do
        (cd $1 && CC=${CC:-/usr/bin/clang} $TOP/.venv/bin/python cfw/tools/build.py cfw/targets/$b/target.json \
            --out $2/$b --no-verify > $2.$b.log 2>&1 || echo "$b: build failed ($2.$b.log)") &
    done
    wait
}
mkdir -p $W
if [ ! -d $W/ref ]; then
    git -C $TOP worktree add -q --detach $W/tree $REF || exit 1
    cp $TOP/cfw/tools/build.py $W/tree/cfw/tools/build.py # (the ID override; older build.py files lack it)
    build $W/tree $W/ref
    git -C $TOP worktree remove --force $W/tree
fi
rm -rf $W/new
build $TOP $W/new
rc=0
for f in playplus-1.3.0/PlayPlus_FreePlay.ppf play-1.6.0/PolyendPlay_FP_RT.ppf play-1.6.0-k66/PolyendPlay_FreePlay.ppf; do
    if cmp -s $W/ref/$f $W/new/$f; then echo "same $f"; else echo "DIFF $f"; rc=1; fi
done
exit $rc
