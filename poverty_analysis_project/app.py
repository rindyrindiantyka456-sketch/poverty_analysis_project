#!/usr/bin/env python3
"""
Streamlit Web App for Indonesia Poverty Analysis Dashboard
Main entry point for the web application
"""

import streamlit as st
import sys
import os

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import the dashboard
from web_visualization import main

if __name__ == "__main__":
    # Run the Streamlit app
    main()