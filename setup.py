"""Setup configuration for ClickHouse Operator CLI."""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="clickhouse-operator",
    version="0.1.0",
    author="ClickHouse Operator Team",
    description="Production-grade CLI tool for managing ClickHouse OSS and Cloud setups",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/your-org/clickhouse-operator",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=[
        "clickhouse-driver>=0.2.0",
        "kubernetes>=24.0.0",
        "boto3>=1.26.0",
        "pydantic>=2.0.0",
        "pyyaml>=6.0",
        "click>=8.0.0",
        "rich>=13.0.0",
        "tabulate>=0.9.0",
        "tenacity>=8.0.0",
        "structlog>=23.0.0",
    ],
    entry_points={
        "console_scripts": [
            "ch-operator=ch_operator.cli:main",
        ],
    },
)

