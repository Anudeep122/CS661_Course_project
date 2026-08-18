#!/usr/bin/env python3
"""Entry point for EnergyShift OWID energy preprocessing pipeline."""

from src.pipeline import run

if __name__ == "__main__":
    run(phases="all")
