"""Setup script for PVTS Simulator."""
from setuptools import setup, find_packages

setup(
    name="pvts-simulator",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "pyyaml>=6.0",
        "numpy>=1.24.0",
        "pandas>=2.0.0",
        "matplotlib>=3.7.0",
    ],
    entry_points={
        'console_scripts': [
            'pvts=pvts_sim.cli:main',
        ],
    },
    python_requires='>=3.10',
)

