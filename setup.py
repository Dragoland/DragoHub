"""
Script de instalación de DragoHub.
"""

from setuptools import setup, find_packages
import os

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = fh.read().splitlines()

setup(
    name="drago-hub",
    version="1.0.0",
    author="Dragoland",
    author_email="norland.chavez333@gmail.com",
    description="Asistente de IA Local Multimodal",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/Dragoland/drago-hub",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.9",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "drago-hub=main:main",
        ],
    },
    include_package_data=True,
    package_data={
        "src": [
            "assets/icons/*",
            "assets/themes/*",
            "assets/sounds/*",
            "assets/fonts/*",
        ],
    },
)