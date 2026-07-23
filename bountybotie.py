#!/usr/bin/env python3
r"""
 ____   __   _  _  __ _  ____  _  _        ____   __  ____  __  ____
(  _ \ /  \ / )( \(  ( \(_  _)( \/ )      (  _ \ /  \(_  _)(  )(  __)
 ) _ ((  O )) \/ (/    /  )(   )  /        ) _ ((  O ) )(   )(  ) _)
(____/ \__/ \____/\_)__) (__) (__/        (____/ \__/ (__) (__)(____)

STANDALONE Subdomain Enumeration Tool
Real-time tool output, native -o file output per tool, cat|sort -u|uniq dedupe

Usage:
    python3 bountybotie.py example.com
    python3 bountybotie.py example.com -w -v
    python3 bountybotie.py example.com -s -o /custom/path
"""

import subprocess
import sys
import glob
from pathlib import Path
from typing import Set, List, Dict
from collections import defaultdict
from datetime import datetime


class SubdomainEnumerator:
    """Standalone multi-tool subdomain enumeration with LIVE OUTPUT"""

    def __init__(self, target: str, output_dir: str = "recon", silent: bool = False, verbose: bool = False, wildcard_filter: bool = False):
        self.target = target
        self.output_dir = Path(output_dir) / target
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.all_subdomains: Set[str] = set()
        self.results_by_tool: Dict[str, Set[str]] = defaultdict(set)
        self.silent = silent
        self.verbose = verbose
        self.wildcard_filter = wildcard_filter
        self.execution_log = []
        self.wildcard_entries = set()

    def _print(self, message: str, level: str = "INFO") -> None:
        if self.silent and level != "ERROR":
            return
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        formatted = f"[{timestamp}] [{level}] {message}"
        print(formatted)
        self.execution_log.append(formatted)

    def _check_tool_exists(self, tool: str) -> bool:
        return subprocess.run(["which", tool], capture_output=True, text=True).returncode == 0

    def _filter_wildcard_dns(self, subdomains: Set[str]) -> Set[str]:
        """Keep one representative *.domain entry instead of every wildcard match"""
        if not self.wildcard_filter:
            return subdomains

        filtered = set()
        wildcard_pattern = f"*.{self.target}"
        for sub in subdomains:
            if sub.startswith("*."):
                if wildcard_pattern not in self.wildcard_entries:
                    filtered.add(wildcard_pattern)
                    self.wildcard_entries.add(wildcard_pattern)
                    self._print(f"  [Wildcard] Keeping: {wildcard_pattern}", "DEBUG")
            else:
                filtered.add(sub)
        return filtered

    def _stream_live(self, cmd: List[str], timeout: int = None) -> subprocess.Popen:
        """Run a command, print its output live as it arrives. Returns the finished process."""
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        for line in process.stdout:
            print(line.rstrip())
        process.wait(timeout=timeout)
        return process

    def _read_lines(self, file_path: Path) -> Set[str]:
        """Read a tool's output file into a clean set of lines"""
        if not file_path.exists():
            return set()
        return set(line.strip() for line in file_path.read_text().splitlines() if line.strip())

    def run_subfinder(self) -> Set[str]:
        """[1/4] subfinder -d {target} -all -recursive -silent -t 100 -o subfinder.txt"""
        self._print(f"\n[1/4] === SUBFINDER ===", "INFO")
        if not self._check_tool_exists("subfinder"):
            self._print("⚠ subfinder not found", "WARN")
            return set()

        out_file = self.output_dir / "subfinder.txt"
        cmd = ["subfinder", "-d", self.target, "-all", "-recursive", "-silent", "-t", "100", "-o", str(out_file)]
        self._print(f"$ {' '.join(cmd)}\n", "INFO")
        self._stream_live(cmd)

        subdomains = self._read_lines(out_file)
        self.results_by_tool['subfinder'] = subdomains
        self._print(f"\n✓ subfinder found: {len(subdomains)} subdomains", "SUCCESS")
        return subdomains

    def run_assetfinder(self) -> Set[str]:
        """[2/4] assetfinder --subs-only {target} | tee assetfinder.txt"""
        self._print(f"\n[2/4] === ASSETFINDER ===", "INFO")
        if not self._check_tool_exists("assetfinder"):
            self._print("⚠ assetfinder not found", "WARN")
            return set()

        out_file = self.output_dir / "assetfinder.txt"
        cmd = ["assetfinder", "--subs-only", self.target]
        self._print(f"$ {' '.join(cmd)} | tee {out_file}\n", "INFO")

        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        lines = []
        for line in process.stdout:
            print(line.rstrip())
            lines.append(line.rstrip())
        process.wait()
        out_file.write_text('\n'.join(lines))

        subdomains = self._read_lines(out_file)
        self.results_by_tool['assetfinder'] = subdomains
        self._print(f"\n✓ assetfinder found: {len(subdomains)} subdomains", "SUCCESS")
        return subdomains

    def run_amass(self) -> Set[str]:
        """[3/4] amass enum -active -d {target} -o amass.txt -t 120 (stoppable with Ctrl+C)"""
        self._print(f"\n[3/4] === AMASS ===", "INFO")
        if not self._check_tool_exists("amass"):
            self._print("⚠ amass not found", "WARN")
            return set()

        out_file = self.output_dir / "amass.txt"
        cmd = ["amass", "enum", "-active", "-d", self.target, "-o", str(out_file), "-t", "120"]
        self._print(f"$ {' '.join(cmd)}", "INFO")
        self._print(f"⚡ Press Ctrl+C anytime to stop and save current results\n", "INFO")

        process = None
        try:
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
            for line in process.stdout:
                print(line.rstrip())
            process.wait(timeout=7260)  # amass's own -t 120 governs; this is just a safety net

        except KeyboardInterrupt:
            self._print(f"\n\n⏹ Amass interrupted by user", "WARN")
            if process:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()

            subdomains = self._read_lines(out_file)  # amass -o writes incrementally, so partial results are on disk
            self._print(f"\n📊 Saved {len(subdomains)} subdomains collected so far", "SUCCESS")
            self.results_by_tool['amass'] = subdomains

            try:
                response = input("\nContinue with next tool (bbot)? [y/n]: ").strip().lower()
                if response not in ('y', 'yes'):
                    self._print("Stopping enumeration", "INFO")
            except KeyboardInterrupt:
                self._print("\nStopping enumeration", "INFO")
            return subdomains

        except subprocess.TimeoutExpired:
            if process:
                process.kill()
            self._print(f"\n⏱ amass timeout", "WARN")

        except Exception as e:
            self._print(f"amass error: {e}", "ERROR")
            return set()

        subdomains = self._read_lines(out_file)
        self.results_by_tool['amass'] = subdomains
        self._print(f"\n✓ amass completed: {len(subdomains)} subdomains", "SUCCESS")
        return subdomains

    def run_bbot(self) -> Set[str]:
        """[4/4] bbot -t {target} -f subdomain-enum -o {output_dir} -y"""
        self._print(f"\n[4/4] === BBOT ===", "INFO")
        if not self._check_tool_exists("bbot"):
            self._print("⚠ bbot not found", "WARN")
            return set()

        cmd = ["bbot", "-t", self.target, "-f", "subdomain-enum", "-o", str(self.output_dir), "-y"]
        self._print(f"$ {' '.join(cmd)}\n", "INFO")
        self._stream_live(cmd)

        # bbot writes its own subdomains.txt inside a scan subfolder under -o
        matches = sorted(glob.glob(str(self.output_dir / "**" / "subdomains.txt"), recursive=True))
        subdomains = self._read_lines(Path(matches[0])) if matches else set()

        self.results_by_tool['bbot'] = subdomains
        self._print(f"\n✓ bbot found: {len(subdomains)} subdomains", "SUCCESS")
        return subdomains

    def enumerate_all(self) -> Set[str]:
        """Run ALL tools SEQUENTIALLY with LIVE OUTPUT"""
        banner = """
 ____   __   _  _  __ _  ____  _  _        ____   __  ____  __  ____
(  _ \\ /  \\ / )( \\(  ( \\(_  _)( \\/ )      (  _ \\ /  \\(_  _)(  )(  __)
 ) _ ((  O )) \\/ (/    /  )(   )  /        ) _ ((  O ) )(   )(  ) _)
(____/ \\__/ \\____/\\_)__) (__) (__/        (____/ \\__/ (__) (__)(____)

         SUBDOMAIN ENUMERATION TOOL
      🚀 Fast | 🎯 Accurate | 💪 Powerful
        """
        print(banner)
        print(f"{'='*70}")
        print(f"Target: {self.target}")
        print(f"Mode: {'SILENT' if self.silent else 'VERBOSE'}")
        print(f"Note: Press Ctrl+C on any tool to stop and save results")
        print(f"{'='*70}")

        try:
            self.run_subfinder()
            self.run_assetfinder()
            self.run_amass()
            self.run_bbot()
        except KeyboardInterrupt:
            self._print("\n\nEnumeration stopped by user", "WARN")

        for tool, subdomains in self.results_by_tool.items():
            if self.wildcard_filter:
                subdomains = self._filter_wildcard_dns(subdomains)
            self.all_subdomains.update(subdomains)

        print(f"\n{'='*70}")
        print(f"ENUMERATION SUMMARY")
        print(f"{'='*70}")
        print(f"  subfinder:   {len(self.results_by_tool['subfinder']):>6} subdomains")
        print(f"  assetfinder: {len(self.results_by_tool['assetfinder']):>6} subdomains")
        print(f"  amass:       {len(self.results_by_tool['amass']):>6} subdomains")
        print(f"  bbot:        {len(self.results_by_tool['bbot']):>6} subdomains")
        print(f"  {'-'*50}")
        print(f"  TOTAL:       {len(self.all_subdomains):>6} unique subdomains")
        print(f"{'='*70}\n")

        return self.all_subdomains

    def save_results(self) -> None:
        """cat subfinder.txt assetfinder.txt amass.txt bbot/subdomains.txt | sort -u | uniq -> domain.txt"""
        try:
            combined_file = self.output_dir / "domain.txt"
            combined_file.write_text('\n'.join(sorted(self.all_subdomains)))
            print(f"[+] {combined_file.name}: {len(self.all_subdomains)} unique subdomains (deduped)")

            log_file = self.output_dir / "execution.log"
            log_file.write_text('\n'.join(self.execution_log))
            print(f"[+] {log_file.name}: complete execution log")

        except Exception as e:
            print(f"[!] Error saving: {e}", file=sys.stderr)

    def get_subdomains(self) -> List[str]:
        return sorted(list(self.all_subdomains))


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="BountyBotie - Subdomain Enumeration",
        epilog="Example: python3 bountybotie.py example.com -w -v"
    )
    parser.add_argument("target", help="Target domain")
    parser.add_argument("-s", "--silent", action="store_true", help="Silent mode")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose mode")
    parser.add_argument("-o", "--output", default="recon", help="Output dir")
    parser.add_argument("-w", "--wildcard-filter", action="store_true",
                        help="Filter wildcard DNS - keep only one *.domain entry")

    args = parser.parse_args()

    enumerator = SubdomainEnumerator(
        target=args.target,
        output_dir=args.output,
        silent=args.silent,
        verbose=args.verbose,
        wildcard_filter=args.wildcard_filter
    )

    subdomains = enumerator.enumerate_all()
    enumerator.save_results()

    if not args.silent:
        print(f"\n✅ Complete! {len(subdomains)} unique subdomains")
        print(f"📁 Output: {enumerator.output_dir}/")
        print(f"\n📄 Files created:")
        print(f"  ├─ subfinder.txt")
        print(f"  ├─ assetfinder.txt")
        print(f"  ├─ amass.txt")
        print(f"  ├─ <scan>/subdomains.txt  (bbot)")
        print(f"  ├─ domain.txt  (final deduped combination)")
        print(f"  └─ execution.log")

    return 0


if __name__ == "__main__":
    sys.exit(main())
