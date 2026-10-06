#!/usr/bin/env python3

import os
import re
import argparse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import mplhep as hep
import sys

# Enforce CMS style
hep.style.use("CMS")

def parse_logs(log_dir, channel, max_mu=10):
    """Parses log files to extract bias (mean) and uncertainty for each polynomial."""
    data = {}

    # Regex to find the polynomial name and the Mean line
    poly_pattern = re.compile(r"==>\s*Processing and fitting pulls for:\s*(\w+)")
    mean_pattern = re.compile(r"Mean\s*=\s*([+-]?\d+\.?\d*(?:[eE][+-]?\d+)?)\s*\+/-\s*([+-]?\d+\.?\d*(?:[eE][+-]?\d+)?)")

    for mu in range(max_mu + 1):
        log_file = os.path.join(log_dir, f"output_{channel}_mu{mu}.log")

        # Skip if log file is missing
        if not os.path.exists(log_file):
            continue

        with open(log_file, 'r') as f:
            current_poly = None
            for line in f:
                # Check for polynomial header
                poly_match = poly_pattern.search(line)
                if poly_match:
                    current_poly = poly_match.group(1)
                    if current_poly not in data:
                        data[current_poly] = {}
                    continue

                # Check for Mean and Error
                if current_poly:
                    mean_match = mean_pattern.search(line)
                    if mean_match:
                        mean_val = float(mean_match.group(1))
                        err_val = float(mean_match.group(2))
                        data[current_poly][mu] = (mean_val, err_val)
                        current_poly = None # Reset until next header

    return data

def plot_pulls(data, channel, out_dir):
    """Generates and saves the pull plot using mplhep."""
    fig, ax = plt.subplots(figsize=(10, 8))

    # Draw reference shading bands and horizontal line scaled for percentages
    ax.axhspan(-20, 20, color='navajowhite', alpha=0.8) # 20% band
    ax.axhspan(-10, 10, color='olivedrab', alpha=0.7)  # 10% band
    ax.axhline(0, color='black', linestyle='--', linewidth=1.5, alpha=0.7) # Center line

    # Add grid
    ax.grid(True, which='major', axis='both', alpha=0.7) # Grid lines

    # Plot each polynomial's data without error bars
    max_y = 0.0
    for poly_name, mu_dict in data.items():
        if not mu_dict:
            continue # Skip if fit completely failed for all mu

        # Sort by mu to ensure correct line connection
        sorted_mu = sorted(mu_dict.keys())
        mu_vals = sorted_mu

        # Apply fractional to percentage transformation: Mean * 100
        mean_vals = [mu_dict[m][0] * 100 for m in sorted_mu]
        max_y = max(30, max(mean_vals))

        ax.plot(
            mu_vals, mean_vals,
            label=poly_name, marker='o', markersize=6,
            linewidth=2, linestyle='-'
        )

    # Set y-axis limits based on the maximum plotted value
    ax.set_ylim(top=max(30, max_y))

    # Styling and Labels
    ax.set_xlabel("Expected signal strength $\mu$") # X-axis label
    ax.set_ylabel("Bias (mean pull) [%]") # Y-axis label

    # Define custom legend handles to include the shaded regions
    handles, labels = ax.get_legend_handles_labels()
    patch20 = mpatches.Patch(color='navajowhite', alpha=0.8, label=r'$\pm 20\%$')
    patch10 = mpatches.Patch(color='olivedrab', alpha=0.7, label=r'$\pm 10\%$')
    handles.extend([patch20, patch10])

    ax.legend(handles=handles, loc="upper right", ncol=2, fontsize=14, frameon=True, framealpha=0.9)
    energy_val = 13
    if "22plus23" in out_dir or "Run3" in out_dir:
        energy_val = 13.6
    hep.cms.label("Preliminary", data=True, com=energy_val, loc=0, ax=ax)

    # Save outputs
    png_path = os.path.join(out_dir, f"{channel}_pull.png")
    pdf_path = os.path.join(out_dir, f"{channel}_pull.pdf")
    fig.tight_layout()
    fig.savefig(png_path)
    fig.savefig(pdf_path)
    print(f"==> Plots saved: {png_path}, {pdf_path}")
    plt.close(fig)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Plot bias study pulls from logs.")
    parser.add_argument("--dir", type=str, required=True, help="Path to the directory containing log files.")
    parser.add_argument("--channel", type=str, required=True, choices=["Hadronic", "Leptonic"], help="Channel name to process.")
    parser.add_argument("--max-mu", type=int, default=10, help="Maximum mu value to scan.")

    args = parser.parse_args(None if sys.argv[1:] else ['--help'])

    print(f"==> Extracting {args.channel} logs from {args.dir}")
    extracted_data = parse_logs(args.dir, args.channel, args.max_mu)

    if not extracted_data or all(len(v) == 0 for v in extracted_data.values()):
        print(f"Error: No valid fit data found for channel {args.channel} in {args.dir}.")
    else:
        plot_pulls(extracted_data, args.channel, args.dir)
