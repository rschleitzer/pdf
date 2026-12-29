# needs: git
# The first build of a program fetches the package from the address its
# declaration names. Here the address is this repository itself, so that
# nothing is asked of the network, and the place fetched packages are kept
# in is a directory of the occasion; what is said is shown with the address.
mkdir away && cd away || exit 1
sed "s|github.com/rschleitzer/pdf|$PDF_ROOT|" ../install-hello.scaly > hello.scaly
SCALY_PACKAGES="$PWD/kept" scaly build hello.scaly -o hello 2>&1 | sed "s|$PDF_ROOT|github.com/rschleitzer/pdf|"
./hello
laid="$(find kept -type d -name 0.2.0)"
echo "kept: $(ls "$laid" | tr '\n' ' ')"
sed -n 's/^published/published:/p' "$laid.fetched"
# a second build fetches nothing
SCALY_PACKAGES="$PWD/kept" scaly build hello.scaly -o hello 2>&1 | sed "s|$PDF_ROOT|github.com/rschleitzer/pdf|"
echo "built again"
