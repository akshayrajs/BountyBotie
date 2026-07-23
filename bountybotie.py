#!/usr/bin/env python3
"""
 ____   __   _  _  __ _  ____  _  _        ____   __  ____  __  ____
(  _ \ /  \ / )( \(  ( \(_  _)( \/ )      (  _ \ /  \(_  _)(  )(  __)
 ) _ ((  O )) \/ (/    /  )(   )  /        ) _ ((  O ) )(   )(  ) _)
(____/ \__/ \____/\_)__) (__) (__/        (____/ \__/ (__) (__)(____)

STANDALONE Web Exploitation Tool
Real-time tool output with live verbosity

Usage:
    python3 bountybotie.py example.com
    python3 bountybotie.py example.com -w -v
    python3 bountybotie.py example.com -s -o /custom/path
"""

import subprocess
import json
import sys
import os
from pathlib import Path
from typing import Set, List, Dict, Tuple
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
        self.tool_order = ['subfinder', 'assetfinder', 'amass', 'bbot']
        self.execution_log = []
        self.wildcard_entries = set()

    def _print(self, message: str, level: str = "INFO") -> None:
        """Print with optional verbosity control"""
        if self.silent and level != "ERROR":
            return
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        formatted = f"[{timestamp}] [{level}] {message}"
        print(formatted)
        self.execution_log.append(formatted)

    def _check_tool_exists(self, tool: str) -> bool:
        """Check if tool is installed"""
        result = subprocess.run(
            ["which", tool],
            capture_output=True,
            text=True
        )
        return result.returncode == 0

    def _filter_wildcard_dns(self, subdomains: Set[str]) -> Set[str]:
        """Filter wildcard DNS entries - keep one representative per wildcard pattern"""
        if not self.wildcard_filter:
            return subdomains

        filtered = set()
        wildcard_pattern = f"*.{self.target}"

        for sub in subdomains:
            # Check if it's a wildcard entry (*.domain.com format)
            if sub.startswith("*."):
                if wildcard_pattern not in self.wildcard_entries:
                    # Keep first wildcard entry found
                    filtered.add(wildcard_pattern)
                    self.wildcard_entries.add(wildcard_pattern)
                    self._print(f"  [Wildcard] Keeping: {wildcard_pattern}", "DEBUG")
            else:
                # Keep non-wildcard entries
                filtered.add(sub)

        return filtered

    def _run_tool_live(self, tool: str, cmd: List[str]) -> Set[str]:
        """Run tool, stream output live, extract ONLY subdomains"""
        subdomains = set()
        output_lines = []

        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )

            # Stream output in real-time
            for line in process.stdout:
                line = line.strip()
                if line:
                    print(line)  # Live output to terminal
                    output_lines.append(line)

            process.wait()

            # Extract clean subdomains from output
            cleaned = set()
            for line in output_lines:
                line = line.strip().strip('[](),"\'')

                # Skip common non-domain lines
                if not line or len(line) < 3:
                    continue
                if any(x in line.lower() for x in ['error', 'warning', 'found', 'scanning', 'running', '[', ']', 'using', 'module', 'searching', 'trying']):
                    continue

                # Check if it looks like a subdomain
                if '.' in line and self.target in line:
                    # Clean special characters
                    subdomain = line.strip('*').strip()
                    if subdomain and subdomain != self.target:
                        cleaned.add(subdomain)

            return cleaned

        except subprocess.TimeoutExpired:
            process.kill()
            return set()
        except Exception as e:
            self._print(f"Error running {tool}: {e}", "ERROR")
            return set()

    def run_subfinder(self) -> Set[str]:
        """[1/4] Subfinder - Active + Recursive"""
        self._print(f"\n[1/4] === SUBFINDER ===", "INFO")

        if not self._check_tool_exists("subfinder"):
            self._print("⚠ subfinder not found", "WARN")
            return set()

        self._print(f"$ subfinder -d {self.target} -all -silent -recursive\n", "INFO")

        subdomains = self._run_tool_live(
            "subfinder",
            ["subfinder", "-d", self.target, "-all", "-silent", "-recursive"]
        )

        self.results_by_tool['subfinder'] = subdomains
        self._print(f"\n✓ subfinder found: {len(subdomains)} subdomains", "SUCCESS")
        return subdomains

    def run_assetfinder(self) -> Set[str]:
        """[2/4] Assetfinder - All sources"""
        self._print(f"\n[2/4] === ASSETFINDER ===", "INFO")

        if not self._check_tool_exists("assetfinder"):
            self._print("⚠ assetfinder not found", "WARN")
            return set()

        self._print(f"$ assetfinder -subs-only {self.target}\n", "INFO")

        subdomains = self._run_tool_live(
            "assetfinder",
            ["assetfinder", "-subs-only", self.target]
        )

        self.results_by_tool['assetfinder'] = subdomains
        self._print(f"\n✓ assetfinder found: {len(subdomains)} subdomains", "SUCCESS")
        return subdomains

    def run_amass(self) -> Set[str]:
        """[3/4] Amass - Active + Brute (120min timeout, stoppable)"""
        self._print(f"\n[3/4] === AMASS ===", "INFO")

        if not self._check_tool_exists("amass"):
            self._print("⚠ amass not found", "WARN")
            return set()

        self._print(f"$ amass enum -active -d {self.target} -brute (120min timeout)", "INFO")
        self._print(f"⚡ Press Ctrl+C anytime to stop and save current results\n", "INFO")

        output_lines = []
        process = None

        try:
            process = subprocess.Popen(
                ["amass", "enum", "-active", "-d", self.target, "-brute"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )

            # Stream output
            for line in iter(process.stdout.readline, ''):
                if line.strip():
                    print(line.rstrip())  # Live output
                    output_lines.append(line.strip())

            process.wait(timeout=7200)  # 120 minutes

        except KeyboardInterrupt:
            # User pressed Ctrl+C - save current results
            self._print(f"\n\n⏹ Amass interrupted by user", "WARN")
            if process:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()

            # Extract clean subdomains
            cleaned = self._extract_subdomains_from_lines(output_lines)
            self._print(f"\n📊 Saved {len(cleaned)} subdomains collected so far", "SUCCESS")
            self.results_by_tool['amass'] = cleaned

            # Ask if user wants to continue
            try:
                response = input("\nContinue with next tool (bbot)? [y/n]: ").strip().lower()
                if response != 'y' and response != 'yes':
                    self._print("Stopping enumeration", "INFO")
                    return cleaned
            except KeyboardInterrupt:
                self._print("\nStopping enumeration", "INFO")
                return cleaned

            return cleaned

        except subprocess.TimeoutExpired:
            if process:
                process.kill()
            self._print(f"\n⏱ amass timeout at 120min", "WARN")
            cleaned = self._extract_subdomains_from_lines(output_lines)
            self.results_by_tool['amass'] = cleaned
            return cleaned

        except Exception as e:
            self._print(f"amass error: {e}", "ERROR")
            return set()

        # Normal completion
        cleaned = self._extract_subdomains_from_lines(output_lines)
        self.results_by_tool['amass'] = cleaned
        self._print(f"\n✓ amass completed: {len(cleaned)} subdomains", "SUCCESS")
        return cleaned

    def _extract_subdomains_from_lines(self, lines: List[str]) -> Set[str]:
        """Extract clean subdomains from raw output lines"""
        cleaned = set()
        for line in lines:
            line = line.strip().strip('[](),"\'')

            # Skip common non-domain lines
            if not line or len(line) < 3:
                continue
            if any(x in line.lower() for x in ['error', 'warning', 'found', 'scanning', 'running', '[', ']', 'using', 'module', 'searching']):
                continue

            # Check if it looks like a subdomain
            if '.' in line and self.target in line:
                subdomain = line.strip('*').strip()
                if subdomain and subdomain != self.target:
                    cleaned.add(subdomain)

        return cleaned

    def run_bbot(self) -> Set[str]:
        """[4/4] BBOT - Subdomain enumeration preset"""
        self._print(f"\n[4/4] === BBOT ===", "INFO")

        if not self._check_tool_exists("bbot"):
            self._print("⚠ bbot not found", "WARN")
            return set()

        self._print(f"$ bbot -t {self.target} -p subdomain-enum -y\n", "INFO")

        subdomains = self._run_tool_live(
            "bbot",
            ["bbot", "-t", self.target, "-p", "subdomain-enum", "-y"]
        )

        self.results_by_tool['bbot'] = subdomains
        self._print(f"\n✓ bbot found: {len(subdomains)} subdomains", "SUCCESS")
        return subdomains

    def enumerate_all(self) -> Set[str]:
        """Run ALL tools SEQUENTIALLY with LIVE OUTPUT"""
        # Print epic ASCII art banner
        banner = """
 ____   __   _  _  __ _  ____  _  _        ____   __  ____  __  ____
(  _ \ /  \ / )( \(  ( \(_  _)( \/ )      (  _ \ /  \(_  _)(  )(  __)
 ) _ ((  O )) \/ (/    /  )(   )  /        ) _ ((  O ) )(   )(  ) _)
(____/ \__/ \____/\_)__) (__) (__/        (____/ \__/ (__) (__)(____)

         Web Exploitation Tool
        """
        print(banner)
        print(f"{'='*70}")
        print(f"SUBDOMAIN ENUMERATION - LIVE OUTPUT")
        print(f"Target: {self.target}")
        print(f"Mode: {'SILENT' if self.silent else 'VERBOSE'}")
        print(f"Note: Press Ctrl+C on any tool to stop and save results")
        print(f"{'='*70}")

        # Run tools ONE AT A TIME
        try:
            self.run_subfinder()
            self.run_assetfinder()
            self.run_amass()
            self.run_bbot()
        except KeyboardInterrupt:
            self._print("\n\nEnumeration stopped by user", "WARN")

        # Merge all results
        for tool, subdomains in self.results_by_tool.items():
            # Apply wildcard filter if enabled
            if self.wildcard_filter:
                subdomains = self._filter_wildcard_dns(subdomains)
            self.all_subdomains.update(subdomains)

        # Summary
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
        """Save: individual tool outputs + final clean output"""
        try:
            # 1. Individual tool outputs (for reference)
            for tool, subdomains in self.results_by_tool.items():
                tool_file = self.output_dir / f"subdomains_{tool}.txt"
                tool_file.write_text('\n'.join(sorted(subdomains)))
                print(f"[+] {tool_file.name}: {len(subdomains)} entries")

            # 2. Final clean output - unique subdomains only (ready for other tools)
            cleaned_subdomains = set()
            for sub in self.all_subdomains:
                sub = sub.strip()
                if sub:
                    # Remove wildcards, keep base domain
                    if sub.startswith("*."):
                        # Keep wildcard representation
                        cleaned_subdomains.add(sub)
                    else:
                        cleaned_subdomains.add(sub)

            final_file = self.output_dir / "subdomains.txt"
            final_file.write_text('\n'.join(sorted(cleaned_subdomains)))
            print(f"[+] {final_file.name}: {len(cleaned_subdomains)} unique (ready for other tools)")

            # 3. Execution log
            log_file = self.output_dir / "execution.log"
            log_file.write_text('\n'.join(self.execution_log))
            print(f"[+] {log_file.name}: complete execution log")

        except Exception as e:
            print(f"[!] Error saving: {e}", file=sys.stderr)

    def _generate_report(self) -> str:
        """Generate markdown report"""
        report = f"""# Subdomain Enumeration Report

**Target:** {self.target}
**Total Unique:** {len(self.all_subdomains)}
**Timestamp:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**Execution:** Sequential with live output

## Tool Results

| Tool | Count |
|------|-------|
| subfinder | {len(self.results_by_tool['subfinder'])} |
| assetfinder | {len(self.results_by_tool['assetfinder'])} |
| amass | {len(self.results_by_tool['amass'])} |
| bbot | {len(self.results_by_tool['bbot'])} |
| **TOTAL** | **{len(self.all_subdomains)}** |

## All Subdomains ({len(self.all_subdomains)})

"""
        for subdomain in sorted(self.all_subdomains):
            report += f"- {subdomain}\n"

        return report

    def get_subdomains(self) -> List[str]:
        """Return sorted list"""
        return sorted(list(self.all_subdomains))


def main():
    """Standalone entry point"""
    import argparse

    parser = argparse.ArgumentParser(
        description="Subdomain Enumeration - Real-time tool output",
        epilog="Example: python3 subdomain_enum.py example.com -w (wildcard filter)"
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
        print(f"  ├─ subdomains_subfinder.txt")
        print(f"  ├─ subdomains_assetfinder.txt")
        print(f"  ├─ subdomains_amass.txt")
        print(f"  ├─ subdomains_bbot.txt")
        print(f"  ├─ subdomains.txt (final output - ready for other tools)")
        print(f"  └─ execution.log")

    return 0


if __name__ == "__main__":
    sys.exit(main())
