%global debug_package %{nil}
%global ghc_cmd ghc914
%global ghc_pkg_cmd ghc-pkg914
Summary:	Glasgow Haskell Compiler
Name:		ghc
Version:	9.14.2
Release:	1
License:	BSD-3-Clause
Group:		Development/Other
Url:		https://www.haskell.org/ghc/
# ghc is always the newest packaged compiler. This version selects
# ghc914. To move it, set ghc_cmd, ghc_pkg_cmd, and Version to the
# new compiler. ghc98, ghc912, ghc7.0, and the earlier hops do not
# provide these command names. They exist only to bootstrap the next
# compiler.
ExclusiveArch:	x86_64 znver1
Source0:	%{name}.rpmlintrc
BuildRequires:	%{ghc_cmd} >= %{version}
BuildRequires:	gcc
BuildRequires:	lld
# The driver links every program with -lgmp and -lnuma. The
# unversioned symlinks come from the devel packages. ghc914's
# runtime requires do not pull them in.
BuildRequires:	pkgconfig(gmp)
BuildRequires:	pkgconfig(numa)
Requires:	%{ghc_cmd} >= %{version}
# host-gcc execs /usr/bin/gcc. The driver links with ld.lld.
Requires:	gcc
Requires:	gcc-c++
Requires:	lld
Requires:	pkgconfig(gmp)
Requires:	pkgconfig(numa)
# 8.2.2 shipped these beside the ghc package.
Obsoletes:	ghc-prof < %{version}
Obsoletes:	ghc-doc < %{version}
Obsoletes:	ghc-devel < %{version}

%description
The ghc command is the newest packaged GHC. This build is GHC %{version}
from the %{ghc_cmd} package. Updating ghc moves the command to the newer
compiler. ghc98, ghc912, ghc7.0, and the earlier hops are only for
bootstrapping the next compiler. They do not provide ghc.

%prep
	true

%build
	true

%install
	set -eu
	mkdir -p %{buildroot}%{_bindir}
	cat > %{buildroot}%{_bindir}/ghc << 'EOF'
#!/bin/sh
exec %{_bindir}/%{ghc_cmd} "$@"
EOF
	cat > %{buildroot}%{_bindir}/ghc-pkg << 'EOF'
#!/bin/sh
exec %{_bindir}/%{ghc_pkg_cmd} "$@"
EOF
	cat > %{buildroot}%{_bindir}/ghci << 'EOF'
#!/bin/sh
exec %{_bindir}/%{ghc_cmd} --interactive "$@"
EOF
	cat > %{buildroot}%{_bindir}/runghc << 'EOF'
#!/bin/sh
libdir=$(%{_bindir}/%{ghc_cmd} --print-libdir) || exit 1
top=${libdir%%/*}
exec "$top/bin/runghc" "$@"
EOF
	cat > %{buildroot}%{_bindir}/haddock << 'EOF'
#!/bin/sh
libdir=$(%{_bindir}/%{ghc_cmd} --print-libdir) || exit 1
top=${libdir%%/*}
exec "$top/bin/haddock" "$@"
EOF
	cat > %{buildroot}%{_bindir}/hp2ps << 'EOF'
#!/bin/sh
libdir=$(%{_bindir}/%{ghc_cmd} --print-libdir) || exit 1
top=${libdir%%/*}
exec "$top/bin/hp2ps" "$@"
EOF
	cat > %{buildroot}%{_bindir}/hpc << 'EOF'
#!/bin/sh
libdir=$(%{_bindir}/%{ghc_cmd} --print-libdir) || exit 1
top=${libdir%%/*}
exec "$top/bin/hpc" "$@"
EOF
	cat > %{buildroot}%{_bindir}/hsc2hs << 'EOF'
#!/bin/sh
set -eu
libdir=$(%{_bindir}/%{ghc_cmd} --print-libdir)
top=${libdir%%/*}
rtsinc=
for d in "$libdir"/*/rts-*/include; do
	if [ -f "$d/HsFFI.h" ]; then
		rtsinc=$d
		break
	fi
done
if [ -z "$rtsinc" ]; then
	echo "ghc: rts include not found under $libdir" >&2
	exit 1
fi
exec "$top/bin/hsc2hs" --template="$libdir/template-hsc.h" --lflag=-fuse-ld=lld "$@" -I"$rtsinc"
EOF
	chmod 755 \
		%{buildroot}%{_bindir}/ghc \
		%{buildroot}%{_bindir}/ghc-pkg \
		%{buildroot}%{_bindir}/ghci \
		%{buildroot}%{_bindir}/runghc \
		%{buildroot}%{_bindir}/haddock \
		%{buildroot}%{_bindir}/hp2ps \
		%{buildroot}%{_bindir}/hpc \
		%{buildroot}%{_bindir}/hsc2hs
	ln -s runghc %{buildroot}%{_bindir}/runhaskell
	set +u

%pre
	if command -v update-alternatives >/dev/null 2>&1; then
		update-alternatives --remove runhaskell %{_bindir}/runghc >/dev/null 2>&1 || :
	fi

%files
%{_bindir}/ghc
%{_bindir}/ghci
%{_bindir}/ghc-pkg
%{_bindir}/runghc
%{_bindir}/runhaskell
%{_bindir}/haddock
%{_bindir}/hsc2hs
%{_bindir}/hp2ps
%{_bindir}/hpc

%check
	set -eu
	export PATH=%{buildroot}%{_bindir}:$PATH
	hash -r
	command -v ghc | grep -q '%{buildroot}'
	test "$(ghc --numeric-version | tr -d '[:space:]')" = "%{version}"
	test "$(ghc --numeric-version | tr -d '[:space:]')" = "%{version}"
	ghc-pkg --version | grep -q '%{version}'
	ghc-pkg list --global | grep -q 'base-'
	grep -q '%{_bindir}/%{ghc_cmd}' %{buildroot}%{_bindir}/ghc
	grep -q 'print-libdir' %{buildroot}%{_bindir}/runghc
	grep -q 'template-hsc.h' %{buildroot}%{_bindir}/hsc2hs
	d=%{_builddir}/ghc-check
	rm -rf "$d"
	mkdir -p "$d"
	cd "$d"
	cat > Main.hs << 'EOF'
main :: IO ()
main = putStrLn "ok"
EOF
	ghc -v0 Main.hs -o mainprog
	test "$(./mainprog)" = "ok"
	printf 'main = putStrLn "rok"\n' > R.hs
	test "$(runghc R.hs)" = "rok"
	test "$(runhaskell R.hs)" = "rok"
	test "$(ghci -ignore-dot-ghci -e 'putStrLn "iok"')" = "iok"
	cat > T.hsc << 'EOF'
module Main where
main = putStrLn "hsc-ok"
EOF
	hsc2hs T.hsc
	ghc -v0 T.hs -o tprog
	test "$(./tprog)" = "hsc-ok"
	haddock --version | grep -q Haddock
	set +u
