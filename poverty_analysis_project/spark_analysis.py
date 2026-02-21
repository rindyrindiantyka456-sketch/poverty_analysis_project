#!/usr/bin/env python3
"""
PySpark Analysis Script - Simplified version for web integration
"""

from pyspark.sql import SparkSession
from pyspark.sql.functions import *
import pandas as pd
import json

def run_spark_analysis():
    """Run PySpark analysis and save results for web app"""
    
    try:
        # Initialize Spark
        spark = SparkSession.builder \
            .appName("Indonesia_Poverty_Analysis") \
            .master("local[*]") \
            .config("spark.driver.memory", "2g") \
            .getOrCreate()
        
        print("Spark session created successfully")
        
        # Load poverty data
        poverty_df = spark.read \
            .option("header", "true") \
            .option("inferSchema", "true") \
            .csv("data/Jumlah dan Persentase Penduduk Miskin Menurut Provinsi, 2024.csv")
        
        # Basic analysis
        poverty_stats = poverty_df.select(
            count("*").alias("total_provinces"),
            mean(col("Persentase Penduduk Miskin - September")).alias("avg_poverty"),
            stddev(col("Persentase Penduduk Miskin - September")).alias("std_poverty"),
            min(col("Persentase Penduduk Miskin - September")).alias("min_poverty"),
            max(col("Persentase Penduduk Miskin - September")).alias("max_poverty")
        ).collect()[0]
        
        # Convert to dictionary
        results = {
            "total_provinces": poverty_stats["total_provinces"],
            "avg_poverty": float(poverty_stats["avg_poverty"]),
            "std_poverty": float(poverty_stats["std_poverty"]),
            "min_poverty": float(poverty_stats["min_poverty"]),
            "max_poverty": float(poverty_stats["max_poverty"])
        }
        
        # Save results to JSON for web app
        with open("spark_results.json", "w") as f:
            json.dump(results, f, indent=2)
        
        print("Analysis completed and saved to spark_results.json")
        
        # Stop Spark
        spark.stop()
        
        return results
        
    except Exception as e:
        print(f"Error in Spark analysis: {e}")
        return None

if __name__ == "__main__":
    run_spark_analysis()