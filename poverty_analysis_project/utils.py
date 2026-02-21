"""
Utility functions for data processing and analysis
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
import json

def clean_province_name(name: str) -> str:
    """Clean province names for consistency"""
    if not isinstance(name, str):
        return str(name)
    
    name_upper = name.upper().strip()
    
    replacements = {
        "DKI JAKARTA": "JAKARTA",
        "DI YOGYAKARTA": "YOGYAKARTA",
        "KEP. ": "KEPULAUAN ",
        "KEP ": "KEPULAUAN ",
        "SULAWESI BARAT": "SULAWESI BARAT",
        "SULAWESI TENGGARA": "SULAWESI TENGGARA",
        "SULAWESI TENGAH": "SULAWESI TENGAH",
        "SULAWESI UTARA": "SULAWESI UTARA",
        "SULAWESI SELATAN": "SULAWESI SELATAN"
    }
    
    for old, new in replacements.items():
        name_upper = name_upper.replace(old, new)
    
    return name_upper

def load_and_clean_data() -> Dict[str, pd.DataFrame]:
    """Load and clean all CSV files"""
    
    data = {}
    
    try:
        print("=" * 50)
        print("MEMUAT DATA DARI FILE CSV...")
        print("=" * 50)
        
        # 1. Load Poverty Data
        print("1. Loading poverty data...")
        poverty_df = pd.read_csv(
            "data/Jumlah dan Persentase Penduduk Miskin Menurut Provinsi, 2024.csv",
            encoding='utf-8'
        )
        print(f"   Poverty data shape: {poverty_df.shape}")
        print(f"   Poverty columns: {poverty_df.columns.tolist()}")
        
        # Clean column names
        poverty_df.columns = [col.strip() for col in poverty_df.columns]
        
        # Find province column
        province_col_poverty = None
        for col in poverty_df.columns:
            if 'provinsi' in str(col).lower():
                province_col_poverty = col
                break
        
        if province_col_poverty:
            poverty_df = poverty_df.rename(columns={province_col_poverty: 'Provinsi'})
            poverty_df['Provinsi'] = poverty_df['Provinsi'].apply(clean_province_name)
            print(f"   Found province column: '{province_col_poverty}' -> 'Provinsi'")
        else:
            # If no province column found, use first column
            poverty_df = poverty_df.rename(columns={poverty_df.columns[0]: 'Provinsi'})
            poverty_df['Provinsi'] = poverty_df['Provinsi'].apply(clean_province_name)
            print(f"   No province column found, using first column as 'Provinsi'")
        
        data['poverty'] = poverty_df
        print(f"   Unique provinces in poverty data: {len(poverty_df['Provinsi'].unique())}")
        
        # 2. Load School Data (handle multi-line header)
        print("\n2. Loading school data...")
        try:
            school_raw = pd.read_csv(
                "data/Jumlah Desa yang Memiliki Fasilitas Sekolah Menurut Provinsi dan Tingkat Pendidikan, 2024.csv",
                encoding='utf-8',
                header=None
            )
            print(f"   School raw data shape: {school_raw.shape}")
            
            # Find where actual data starts (skip headers)
            data_start_idx = None
            for i in range(min(20, len(school_raw))):
                if isinstance(school_raw.iloc[i, 0], str) and "ACEH" in school_raw.iloc[i, 0].upper():
                    data_start_idx = i
                    break
            
            if data_start_idx is not None:
                school_df = school_raw.iloc[data_start_idx:].reset_index(drop=True)
                print(f"   Data starts at row: {data_start_idx}")
                
                # Set column names
                if len(school_df.columns) >= 6:
                    school_df.columns = ['provinsi', 'sd_count', 'smp_count', 'smu_count', 'smk_count', 'pt_count'][:len(school_df.columns)]
                else:
                    school_df.columns = [f'col_{i}' for i in range(len(school_df.columns))]
                    if len(school_df.columns) > 0:
                        school_df = school_df.rename(columns={'col_0': 'provinsi'})
                
                school_df['provinsi'] = school_df['provinsi'].apply(clean_province_name)
                
                # Convert to numeric
                for col in ['sd_count', 'smp_count', 'smu_count', 'smk_count', 'pt_count']:
                    if col in school_df.columns:
                        school_df[col] = pd.to_numeric(school_df[col], errors='coerce')
                
                # Calculate total facilities
                facility_cols = [col for col in ['sd_count', 'smp_count', 'smu_count', 'smk_count', 'pt_count'] if col in school_df.columns]
                if facility_cols:
                    school_df['total_facilities'] = school_df[facility_cols].sum(axis=1, skipna=True)
                
                data['school'] = school_df
                print(f"   School data shape after cleaning: {school_df.shape}")
            else:
                print("   Could not find data start, creating empty DataFrame")
                data['school'] = pd.DataFrame(columns=['provinsi', 'sd_count', 'smp_count', 'smu_count', 'smk_count', 'pt_count', 'total_facilities'])
                
        except Exception as e:
            print(f"   Error loading school data: {e}")
            data['school'] = pd.DataFrame(columns=['provinsi', 'sd_count', 'smp_count', 'smu_count', 'smk_count', 'pt_count', 'total_facilities'])
        
        # 3. Load Internet Data
        print("\n3. Loading internet data...")
        try:
            internet_raw = pd.read_csv(
                "data/Persentase Penduduk Usia 5 Tahun ke Atas  yang Pernah Mengakses Internet dalam 3 Bulan Terakhir menurut Provinsi dan Jenjang Pendidikan yang Sedang Diduduki, 2024.csv",
                encoding='utf-8',
                header=None
            )
            print(f"   Internet raw data shape: {internet_raw.shape}")
            
            # Find where actual data starts
            data_start_idx = None
            for i in range(min(20, len(internet_raw))):
                if isinstance(internet_raw.iloc[i, 0], str) and "ACEH" in internet_raw.iloc[i, 0].upper():
                    data_start_idx = i
                    break
            
            if data_start_idx is not None:
                internet_df = internet_raw.iloc[data_start_idx:].reset_index(drop=True)
                print(f"   Data starts at row: {data_start_idx}")
                
                # Set column names
                if len(internet_df.columns) >= 6:
                    internet_df.columns = ['provinsi', 'internet_sd', 'internet_smp', 'internet_sma', 'internet_diploma', 'internet_s1'][:len(internet_df.columns)]
                else:
                    internet_df.columns = [f'col_{i}' for i in range(len(internet_df.columns))]
                    if len(internet_df.columns) > 0:
                        internet_df = internet_df.rename(columns={'col_0': 'provinsi'})
                
                internet_df['provinsi'] = internet_df['provinsi'].apply(clean_province_name)
                
                # Convert to numeric
                for col in ['internet_sd', 'internet_smp', 'internet_sma', 'internet_diploma', 'internet_s1']:
                    if col in internet_df.columns:
                        internet_df[col] = pd.to_numeric(internet_df[col], errors='coerce')
                
                data['internet'] = internet_df
                print(f"   Internet data shape after cleaning: {internet_df.shape}")
            else:
                print("   Could not find data start, creating empty DataFrame")
                data['internet'] = pd.DataFrame(columns=['provinsi', 'internet_sd', 'internet_smp', 'internet_sma', 'internet_diploma', 'internet_s1'])
                
        except Exception as e:
            print(f"   Error loading internet data: {e}")
            data['internet'] = pd.DataFrame(columns=['provinsi', 'internet_sd', 'internet_smp', 'internet_sma', 'internet_diploma', 'internet_s1'])
        
        # 4. Load Unemployment Data
        print("\n4. Loading unemployment data...")
        try:
            unemployment_raw = pd.read_csv(
                "data/Tingkat Pengangguran Terbuka Menurut Provinsi, 2024.csv",
                encoding='utf-8',
                header=None
            )
            print(f"   Unemployment raw data shape: {unemployment_raw.shape}")
            
            # Find where actual data starts
            data_start_idx = None
            for i in range(min(20, len(unemployment_raw))):
                if isinstance(unemployment_raw.iloc[i, 0], str) and "ACEH" in unemployment_raw.iloc[i, 0].upper():
                    data_start_idx = i
                    break
            
            if data_start_idx is not None:
                unemployment_df = unemployment_raw.iloc[data_start_idx:].reset_index(drop=True)
                print(f"   Data starts at row: {data_start_idx}")
                
                # Set column names
                if len(unemployment_df.columns) >= 4:
                    unemployment_df.columns = ['provinsi', 'unemp_feb', 'unemp_aug', 'unemp_yearly'][:len(unemployment_df.columns)]
                else:
                    unemployment_df.columns = [f'col_{i}' for i in range(len(unemployment_df.columns))]
                    if len(unemployment_df.columns) > 0:
                        unemployment_df = unemployment_df.rename(columns={'col_0': 'provinsi'})
                
                unemployment_df['provinsi'] = unemployment_df['provinsi'].apply(clean_province_name)
                
                # Convert to numeric
                for col in ['unemp_feb', 'unemp_aug']:
                    if col in unemployment_df.columns:
                        unemployment_df[col] = pd.to_numeric(unemployment_df[col], errors='coerce')
                
                # Calculate average unemployment
                if 'unemp_feb' in unemployment_df.columns and 'unemp_aug' in unemployment_df.columns:
                    unemployment_df['unemp_avg'] = unemployment_df[['unemp_feb', 'unemp_aug']].mean(axis=1)
                elif 'unemp_feb' in unemployment_df.columns:
                    unemployment_df['unemp_avg'] = unemployment_df['unemp_feb']
                elif 'unemp_aug' in unemployment_df.columns:
                    unemployment_df['unemp_avg'] = unemployment_df['unemp_aug']
                
                data['unemployment'] = unemployment_df
                print(f"   Unemployment data shape after cleaning: {unemployment_df.shape}")
            else:
                print("   Could not find data start, creating empty DataFrame")
                data['unemployment'] = pd.DataFrame(columns=['provinsi', 'unemp_feb', 'unemp_aug', 'unemp_avg'])
                
        except Exception as e:
            print(f"   Error loading unemployment data: {e}")
            data['unemployment'] = pd.DataFrame(columns=['provinsi', 'unemp_feb', 'unemp_aug', 'unemp_avg'])
        
        # 5. Merge all data
        print("\n5. Merging all data...")
        
        # Start with poverty data
        merged_df = poverty_df.copy()
        
        # Merge school data
        if 'school' in data and not data['school'].empty and 'provinsi' in data['school'].columns:
            merged_df = merged_df.merge(data['school'], left_on='Provinsi', right_on='provinsi', how='left')
            print(f"   After merging school data: {merged_df.shape}")
        else:
            print("   Skipping school data merge (empty or no province column)")
        
        # Merge internet data
        if 'internet' in data and not data['internet'].empty and 'provinsi' in data['internet'].columns:
            merged_df = merged_df.merge(data['internet'], left_on='Provinsi', right_on='provinsi', how='left')
            print(f"   After merging internet data: {merged_df.shape}")
        else:
            print("   Skipping internet data merge (empty or no province column)")
        
        # Merge unemployment data
        if 'unemployment' in data and not data['unemployment'].empty and 'provinsi' in data['unemployment'].columns:
            merged_df = merged_df.merge(data['unemployment'], left_on='Provinsi', right_on='provinsi', how='left')
            print(f"   After merging unemployment data: {merged_df.shape}")
        else:
            print("   Skipping unemployment data merge (empty or no province column)")
        
        # Clean column names
        merged_df.columns = [col.replace(' ', '_').lower() for col in merged_df.columns]
        
        # Ensure we have a 'provinsi' column (lowercase)
        if 'provinsi' not in merged_df.columns:
            # Try to find and rename province column
            for col in merged_df.columns:
                if 'provinsi' in col.lower():
                    merged_df = merged_df.rename(columns={col: 'provinsi'})
                    break
        
        # Calculate additional metrics
        # Find poverty rate column
        poverty_rate_col = None
        for col in merged_df.columns:
            if 'persentase' in col.lower() or 'kemiskinan' in col.lower() or 'poverty' in col.lower():
                if merged_df[col].dtype in ['int64', 'float64'] or merged_df[col].apply(lambda x: isinstance(x, (int, float, np.number))).any():
                    poverty_rate_col = col
                    break
        
        if poverty_rate_col:
            merged_df['poverty_rate'] = pd.to_numeric(merged_df[poverty_rate_col], errors='coerce')
            print(f"   Found poverty rate column: '{poverty_rate_col}' -> 'poverty_rate'")
        else:
            print("   Warning: Could not find poverty rate column")
            merged_df['poverty_rate'] = np.nan
        
        # Find poor population column
        poor_pop_col = None
        for col in merged_df.columns:
            if 'jumlah' in col.lower() or 'penduduk' in col.lower() or 'poor' in col.lower():
                if merged_df[col].dtype in ['int64', 'float64'] or merged_df[col].apply(lambda x: isinstance(x, (int, float, np.number))).any():
                    poor_pop_col = col
                    break
        
        if poor_pop_col:
            merged_df['poor_population'] = pd.to_numeric(merged_df[poor_pop_col], errors='coerce')
            print(f"   Found poor population column: '{poor_pop_col}' -> 'poor_population'")
        else:
            print("   Warning: Could not find poor population column")
            merged_df['poor_population'] = np.nan
        
        data['merged'] = merged_df
        
        print("\n" + "=" * 50)
        print("DATA LOADING SUMMARY:")
        print("=" * 50)
        print(f"Final merged DataFrame shape: {merged_df.shape}")
        print(f"Columns in merged data: {merged_df.columns.tolist()}")
        print(f"Sample provinces: {merged_df['provinsi'].head().tolist() if 'provinsi' in merged_df.columns else 'No province column'}")
        print(f"Poverty rate stats: Min={merged_df['poverty_rate'].min():.2f}, Max={merged_df['poverty_rate'].max():.2f}, Mean={merged_df['poverty_rate'].mean():.2f}")
        print("✅ Data loading completed successfully!")
        print("=" * 50)
        
    except Exception as e:
        print(f"\n❌ Error loading data: {e}")
        import traceback
        traceback.print_exc()
        print("\n⚠️ Creating sample data for demonstration...")
        data = create_sample_data()
    
    return data

def create_sample_data() -> Dict[str, pd.DataFrame]:
    """Create sample data for demonstration"""
    print("\n📊 Creating sample data for demonstration...")
    
    provinces = [
        "ACEH", "SUMATERA UTARA", "SUMATERA BARAT", "RIAU", "JAMBI",
        "SUMATERA SELATAN", "BENGKULU", "LAMPUNG", "JAKARTA", "JAWA BARAT",
        "JAWA TENGAH", "YOGYAKARTA", "JAWA TIMUR", "BANTEN", "BALI",
        "NUSA TENGGARA BARAT", "NUSA TENGGARA TIMUR", "KALIMANTAN BARAT",
        "KALIMANTAN TENGAH", "KALIMANTAN SELATAN", "KALIMANTAN TIMUR",
        "SULAWESI UTARA", "SULAWESI TENGAH", "SULAWESI SELATAN", "GORONTALO",
        "SULAWESI BARAT", "MALUKU", "MALUKU UTARA", "PAPUA BARAT", "PAPUA"
    ]
    
    np.random.seed(42)
    
    # Poverty data
    poverty_data = {
        'Provinsi': provinces,
        'Persentase Kemiskinan': np.random.uniform(3, 25, len(provinces)),
        'Jumlah Penduduk Miskin (ribu)': np.random.randint(100, 5000, len(provinces))
    }
    
    # School data
    school_data = {
        'provinsi': provinces,
        'sd_count': np.random.randint(100, 6000, len(provinces)),
        'smp_count': np.random.randint(50, 3000, len(provinces)),
        'smu_count': np.random.randint(20, 1000, len(provinces)),
        'smk_count': np.random.randint(10, 500, len(provinces)),
        'pt_count': np.random.randint(5, 100, len(provinces)),
        'total_facilities': np.random.randint(500, 10000, len(provinces))
    }
    
    # Internet data
    internet_data = {
        'provinsi': provinces,
        'internet_sd': np.random.uniform(10, 50, len(provinces)),
        'internet_smp': np.random.uniform(20, 60, len(provinces)),
        'internet_sma': np.random.uniform(30, 70, len(provinces)),
        'internet_diploma': np.random.uniform(40, 80, len(provinces)),
        'internet_s1': np.random.uniform(50, 90, len(provinces))
    }
    
    # Unemployment data
    unemployment_data = {
        'provinsi': provinces,
        'unemp_feb': np.random.uniform(2, 8, len(provinces)),
        'unemp_aug': np.random.uniform(2, 8, len(provinces)),
        'unemp_avg': np.random.uniform(2, 8, len(provinces))
    }
    
    # Merge data
    merged_df = pd.DataFrame(poverty_data)
    merged_df = merged_df.rename(columns={'Provinsi': 'provinsi'})
    merged_df = merged_df.merge(pd.DataFrame(school_data), on='provinsi', how='left')
    merged_df = merged_df.merge(pd.DataFrame(internet_data), on='provinsi', how='left')
    merged_df = merged_df.merge(pd.DataFrame(unemployment_data), on='provinsi', how='left')
    
    # Add calculated columns
    merged_df['poverty_rate'] = merged_df['Persentase Kemiskinan']
    merged_df['poor_population'] = merged_df['Jumlah Penduduk Miskin (ribu)']
    
    # Clean column names
    merged_df.columns = [col.replace(' ', '_').lower() for col in merged_df.columns]
    
    print(f"✅ Sample data created. Shape: {merged_df.shape}")
    print(f"   Columns: {merged_df.columns.tolist()}")
    
    return {
        'poverty': pd.DataFrame(poverty_data),
        'school': pd.DataFrame(school_data),
        'internet': pd.DataFrame(internet_data),
        'unemployment': pd.DataFrame(unemployment_data),
        'merged': merged_df
    }

def get_province_coordinates() -> Dict[str, Tuple[float, float]]:
    """Get approximate coordinates for Indonesian provinces"""
    coordinates = {
        "ACEH": (4.6951, 96.7494),
        "SUMATERA UTARA": (2.1154, 99.5451),
        "SUMATERA BARAT": (-0.7399, 100.8000),
        "RIAU": (0.2933, 101.7068),
        "JAMBI": (-1.6101, 103.6131),
        "SUMATERA SELATAN": (-3.3194, 103.9144),
        "BENGKULU": (-3.5778, 102.3460),
        "LAMPUNG": (-4.5586, 105.4068),
        "JAKARTA": (-6.2088, 106.8456),
        "JAWA BARAT": (-6.9147, 107.6098),
        "JAWA TENGAH": (-7.1509, 110.1403),
        "YOGYAKARTA": (-7.7956, 110.3695),
        "JAWA TIMUR": (-7.2504, 112.7688),
        "BANTEN": (-6.1200, 106.1503),
        "BALI": (-8.4095, 115.1889),
        "NUSA TENGGARA BARAT": (-8.6529, 117.3616),
        "NUSA TENGGARA TIMUR": (-8.6574, 121.0794),
        "KALIMANTAN BARAT": (-0.2788, 111.4753),
        "KALIMANTAN TENGAH": (-1.6815, 113.3824),
        "KALIMANTAN SELATAN": (-3.0921, 115.2838),
        "KALIMANTAN TIMUR": (0.5387, 116.4194),
        "SULAWESI UTARA": (0.6247, 123.9750),
        "SULAWESI TENGAH": (-1.4300, 121.4456),
        "SULAWESI SELATAN": (-3.6688, 119.9741),
        "GORONTALO": (0.5435, 123.0568),
        "SULAWESI BARAT": (-2.4976, 119.3919),
        "MALUKU": (-3.2385, 130.1453),
        "MALUKU UTARA": (0.6306, 127.9325),
        "PAPUA BARAT": (-0.8615, 134.0620),
        "PAPUA": (-2.5333, 140.7167)
    }
    return coordinates

def calculate_statistics(df: pd.DataFrame) -> Dict:
    """Calculate key statistics from the data"""
    stats = {}
    
    if 'poverty_rate' in df.columns:
        stats['avg_poverty'] = df['poverty_rate'].mean()
        stats['max_poverty'] = df['poverty_rate'].max()
        stats['min_poverty'] = df['poverty_rate'].min()
        stats['median_poverty'] = df['poverty_rate'].median()
        
        # Count provinces by poverty level
        stats['high_poverty'] = len(df[df['poverty_rate'] > 15])
        stats['medium_poverty'] = len(df[(df['poverty_rate'] >= 8) & (df['poverty_rate'] <= 15)])
        stats['low_poverty'] = len(df[df['poverty_rate'] < 8])
    
    if 'unemp_avg' in df.columns:
        stats['avg_unemployment'] = df['unemp_avg'].mean()
    
    if 'internet_s1' in df.columns:
        stats['avg_internet'] = df['internet_s1'].mean()
    
    if 'total_facilities' in df.columns:
        stats['total_schools'] = df['total_facilities'].sum()
    
    return stats