#!/usr/bin/env python3
"""WSGI entry point for survey application"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from app import app

if __name__ == "__main__":
    app.run()
