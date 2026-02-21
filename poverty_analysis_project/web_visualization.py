"""
Web Visualization Dashboard for Indonesia Poverty Analysis
Using Streamlit for interactive visualizations
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import matplotlib.pyplot as plt
import seaborn as sns
import altair as alt
from typing import Dict, List, Tuple
import folium
from streamlit_folium import folium_static
from utils import load_and_clean_data, get_province_coordinates, calculate_statistics

# Page configuration
st.set_page_config(
    page_title="Analisis Kemiskinan Indonesia 2024",
    page_icon="🇮🇩",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1E3A8A;
        text-align: center;
        margin-bottom: 2rem;
        background: linear-gradient(90deg, #1E3A8A, #3B82F6);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-weight: bold;
    }
    .sub-header {
        font-size: 1.5rem;
        color: #374151;
        margin-top: 1.5rem;
        margin-bottom: 1rem;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid #E5E7EB;
    }
    .metric-card {
        background-color: #F3F4F6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #3B82F6;
        margin-bottom: 1rem;
    }
    .province-table {
        font-size: 0.9rem;
    }
    .debug-info {
        font-size: 0.8rem;
        color: #6B7280;
        background-color: #F9FAFB;
        padding: 0.5rem;
        border-radius: 0.25rem;
        border-left: 3px solid #6B7280;
        margin: 0.5rem 0;
    }
    .metric-highlight {
        background-color: #EFF6FF;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #3B82F6;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

def create_metric_visualization(df: pd.DataFrame, metric_col: str, title: str = None):
    """Create visualization for a specific metric"""
    
    if not metric_col or metric_col not in df.columns:
        return None
    
    # Metric display names
    metric_names = {
        'poverty_rate': 'Tingkat Kemiskinan',
        'unemp_avg': 'Pengangguran',
        'internet_s1': 'Akses Internet S1+',
        'total_facilities': 'Fasilitas Pendidikan'
    }
    
    # Color scales for different metrics
    color_scales = {
        'poverty_rate': 'Reds',
        'unemp_avg': 'Oranges',
        'internet_s1': 'Greens',
        'total_facilities': 'Blues'
    }
    
    metric_label = metric_names.get(metric_col, metric_col.replace('_', ' ').title())
    
    # Create sorted data
    sorted_df = df.sort_values(metric_col, ascending=False).copy()
    
    # Create visualization
    fig = px.bar(
        sorted_df,
        x='provinsi',
        y=metric_col,
        color=metric_col,
        color_continuous_scale=color_scales.get(metric_col, 'Viridis'),
        title=title or f"{metric_label} per Provinsi",
        labels={
            metric_col: metric_label,
            'provinsi': 'Provinsi'
        },
        hover_data=['provinsi', metric_col]
    )
    
    fig.update_layout(
        xaxis_tickangle=45,
        height=400,
        showlegend=False,
        hovermode='closest'
    )
    
    return fig

def create_dashboard():
    """Main dashboard function"""
    
    # Header
    st.markdown("<h1 class='main-header'>📊 Dashboard Analisis Kemiskinan Indonesia 2024</h1>", unsafe_allow_html=True)
    st.markdown("***Sistem Pengolahan dan Analisis Big Data untuk Mendukung Pengambilan Keputusan Berbasis Data***")
    
    # Load data
    with st.spinner("Memuat data dari file CSV... Ini mungkin butuh waktu beberapa detik."):
        data = load_and_clean_data()
        
        if 'merged' not in data:
            st.error("❌ Gagal memuat data. Aplikasi akan menggunakan data contoh.")
            st.stop()
        
        merged_df = data['merged']
        
        # Debug: show DataFrame info in sidebar
        with st.sidebar.expander("🔍 Debug Info", expanded=False):
            st.write("**DataFrame Info:**")
            st.write(f"Shape: {merged_df.shape}")
            st.write(f"Columns ({len(merged_df.columns)}):")
            for i, col in enumerate(merged_df.columns):
                st.write(f"  {i+1}. {col} ({merged_df[col].dtype})")
            
            if 'provinsi' in merged_df.columns:
                st.write(f"\n**Province Data:**")
                st.write(f"Total unique provinces: {len(merged_df['provinsi'].unique())}")
                st.write("Sample provinces:")
                st.write(merged_df['provinsi'].head(10).tolist())
    
    # Sidebar
    st.sidebar.image("https://upload.wikimedia.org/wikipedia/commons/9/9f/Flag_of_Indonesia.svg", width=100)
    st.sidebar.title("🔧 Pengaturan Analisis")
    
    # Province selector
    st.sidebar.markdown("### 🌍 Pemilihan Provinsi")
    
    if 'provinsi' in merged_df.columns:
        # Get unique provinces, handle NaN values
        provinces = merged_df['provinsi'].dropna().astype(str).unique().tolist()
        provinces = sorted([p for p in provinces if p and p.strip()])
        
        if provinces:
            selected_provinces = st.sidebar.multiselect(
                "Pilih Provinsi untuk Ditanpilkan:",
                provinces,
                default=provinces[:min(5, len(provinces))] if len(provinces) > 0 else []
            )
            
            # Filter data based on selection
            if selected_provinces:
                filtered_df = merged_df[merged_df['provinsi'].isin(selected_provinces)].copy()
                st.sidebar.success(f"✅ Menampilkan {len(selected_provinces)} provinsi")
            else:
                filtered_df = merged_df.copy()
                st.sidebar.info("ℹ️ Menampilkan semua provinsi")
        else:
            st.sidebar.warning("⚠️ Tidak ada data provinsi yang ditemukan")
            filtered_df = merged_df.copy()
            selected_provinces = []
    else:
        # Try to find province column
        province_col = None
        for col in merged_df.columns:
            if merged_df[col].dtype == 'object' and len(merged_df[col].unique()) > 5:
                province_col = col
                break
        
        if province_col:
            st.sidebar.warning(f"⚠️ Menggunakan kolom '{province_col}' sebagai pengganti 'provinsi'")
            merged_df = merged_df.rename(columns={province_col: 'provinsi'})
            provinces = sorted(merged_df['provinsi'].dropna().astype(str).unique().tolist())
            
            if provinces:
                selected_provinces = st.sidebar.multiselect(
                    "Pilih Provinsi untuk Ditanpilkan:",
                    provinces,
                    default=provinces[:min(5, len(provinces))]
                )
                
                if selected_provinces:
                    filtered_df = merged_df[merged_df['provinsi'].isin(selected_provinces)].copy()
                else:
                    filtered_df = merged_df.copy()
            else:
                filtered_df = merged_df.copy()
                selected_provinces = []
        else:
            st.sidebar.error("❌ Kolom 'provinsi' tidak ditemukan dalam data")
            filtered_df = merged_df.copy()
            selected_provinces = []
    
    # Analysis type selector
    st.sidebar.markdown("### 📊 Jenis Analisis")
    analysis_type = st.sidebar.selectbox(
        "Pilih jenis analisis:",
        ["Overview", "Kemiskinan", "Pendidikan", "Digital", "Ketenagakerjaan", "Korelasi"],
        index=0
    )
    
    # Metric selector
    st.sidebar.markdown("### 📈 Metrik Utama")
    
    available_metrics = []
    metric_mapping = {}
    metric_display_names = {}
    
    if 'poverty_rate' in filtered_df.columns:
        available_metrics.append("Tingkat Kemiskinan")
        metric_mapping["Tingkat Kemiskinan"] = 'poverty_rate'
        metric_display_names['poverty_rate'] = "Tingkat Kemiskinan"
    
    if 'unemp_avg' in filtered_df.columns:
        available_metrics.append("Pengangguran")
        metric_mapping["Pengangguran"] = 'unemp_avg'
        metric_display_names['unemp_avg'] = "Pengangguran"
    
    if 'internet_s1' in filtered_df.columns:
        available_metrics.append("Akses Internet")
        metric_mapping["Akses Internet"] = 'internet_s1'
        metric_display_names['internet_s1'] = "Akses Internet"
    
    if 'total_facilities' in filtered_df.columns:
        available_metrics.append("Fasilitas Pendidikan")
        metric_mapping["Fasilitas Pendidikan"] = 'total_facilities'
        metric_display_names['total_facilities'] = "Fasilitas Pendidikan"
    
    if available_metrics:
        selected_metric_name = st.sidebar.selectbox(
            "Pilih metrik utama untuk analisis:",
            available_metrics,
            index=0
        )
        selected_metric = metric_mapping.get(selected_metric_name, 'poverty_rate')
        st.sidebar.info(f"📊 Metrik aktif: **{selected_metric_name}**")
    else:
        st.sidebar.warning("⚠️ Tidak ada metrik yang tersedia")
        selected_metric = None
        selected_metric_name = None
    
    # Show data summary
    with st.sidebar.expander("📋 Ringkasan Data", expanded=False):
        st.write(f"**Total Data:** {len(filtered_df)} baris")
        st.write(f"**Total Kolom:** {len(filtered_df.columns)}")
        
        if 'provinsi' in filtered_df.columns:
            st.write(f"**Jumlah Provinsi:** {len(filtered_df['provinsi'].unique())}")
        
        if selected_metric and selected_metric in filtered_df.columns:
            metric_data = filtered_df[selected_metric].dropna()
            if len(metric_data) > 0:
                st.write(f"**Rata-rata {selected_metric_name}:** {metric_data.mean():.1f}")
    
    # Show raw data option
    show_raw_data = st.sidebar.checkbox("📁 Tampilkan Data Mentah", value=False)
    
    # Main content based on analysis type
    st.sidebar.markdown("---")
    
    # Display analysis based on selection
    if analysis_type == "Overview":
        show_overview(filtered_df, data, selected_metric, selected_metric_name)
    elif analysis_type == "Kemiskinan":
        show_poverty_analysis(filtered_df, selected_metric, selected_metric_name)
    elif analysis_type == "Pendidikan":
        show_education_analysis(filtered_df, selected_metric, selected_metric_name)
    elif analysis_type == "Digital":
        show_digital_analysis(filtered_df, selected_metric, selected_metric_name)
    elif analysis_type == "Ketenagakerjaan":
        show_employment_analysis(filtered_df, selected_metric, selected_metric_name)
    elif analysis_type == "Korelasi":
        show_correlation_analysis(filtered_df, selected_metric, selected_metric_name)
    
    # Show raw data if requested
    if show_raw_data:
        st.sidebar.markdown("---")
        st.sidebar.markdown("### 📊 Data Mentah")
        st.sidebar.dataframe(filtered_df.head(10))
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #6B7280; font-size: 0.9rem;'>
        <p>Dibangun dengan Streamlit & PySpark | Data Sumber: BPS Indonesia 2024</p>
        <p>© 2024 Sistem Analisis Data Kemiskinan Indonesia</p>
    </div>
    """, unsafe_allow_html=True)

def show_overview(df: pd.DataFrame, data: Dict, selected_metric: str = None, selected_metric_name: str = None):
    """Show overview dashboard"""
    
    st.markdown("<h2 class='sub-header'>📈 Dashboard Overview</h2>", unsafe_allow_html=True)
    
    # Key Metrics
    st.markdown("### 📊 Metrik Utama")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if 'poverty_rate' in df.columns:
            avg_poverty = df['poverty_rate'].mean()
            st.metric(
                label="Rata-rata Kemiskinan",
                value=f"{avg_poverty:.1f}%" if not pd.isna(avg_poverty) else "N/A",
                delta=f"Nasional: {data['merged']['poverty_rate'].mean():.1f}%" if 'poverty_rate' in data['merged'].columns and not pd.isna(data['merged']['poverty_rate'].mean()) else ""
            )
        else:
            st.metric(label="Rata-rata Kemiskinan", value="N/A")
    
    with col2:
        if 'unemp_avg' in df.columns:
            avg_unemp = df['unemp_avg'].mean()
            st.metric(
                label="Rata-rata Pengangguran",
                value=f"{avg_unemp:.1f}%" if not pd.isna(avg_unemp) else "N/A",
                delta_color="inverse"
            )
        else:
            st.metric(label="Rata-rata Pengangguran", value="N/A")
    
    with col3:
        if 'internet_s1' in df.columns:
            avg_internet = df['internet_s1'].mean()
            st.metric(
                label="Akses Internet (S1+)",
                value=f"{avg_internet:.1f}%" if not pd.isna(avg_internet) else "N/A",
                delta_color="off"
            )
        else:
            st.metric(label="Akses Internet (S1+)", value="N/A")
    
    with col4:
        if 'total_facilities' in df.columns:
            total_schools = df['total_facilities'].sum()
            st.metric(
                label="Total Fasilitas Pendidikan",
                value=f"{int(total_schools):,}" if not pd.isna(total_schools) else "N/A",
                delta=""
            )
        else:
            st.metric(label="Total Fasilitas Pendidikan", value="N/A")
    
    # Highlight selected metric
    if selected_metric and selected_metric in df.columns:
        st.markdown(f"### 🎯 Metrik Terpilih: **{selected_metric_name}**")
        
        metric_data = df[selected_metric].dropna()
        if len(metric_data) > 0:
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                avg_val = metric_data.mean()
                st.metric(
                    label=f"Rata-rata {selected_metric_name}",
                    value=f"{avg_val:.1f}{'%' if selected_metric in ['poverty_rate', 'unemp_avg', 'internet_s1'] else ''}"
                )
            
            with col2:
                max_val = metric_data.max()
                max_province = df.loc[df[selected_metric].idxmax(), 'provinsi'] if 'provinsi' in df.columns else "N/A"
                st.metric(
                    label=f"Tertinggi",
                    value=f"{max_val:.1f}{'%' if selected_metric in ['poverty_rate', 'unemp_avg', 'internet_s1'] else ''}",
                    delta=f"{max_province}"
                )
            
            with col3:
                min_val = metric_data.min()
                min_province = df.loc[df[selected_metric].idxmin(), 'provinsi'] if 'provinsi' in df.columns else "N/A"
                st.metric(
                    label=f"Terendah",
                    value=f"{min_val:.1f}{'%' if selected_metric in ['poverty_rate', 'unemp_avg', 'internet_s1'] else ''}",
                    delta=f"{min_province}"
                )
            
            with col4:
                std_val = metric_data.std()
                st.metric(
                    label="Standar Deviasi",
                    value=f"{std_val:.1f}{'%' if selected_metric in ['poverty_rate', 'unemp_avg', 'internet_s1'] else ''}",
                    delta="Variabilitas"
                )
    
    # Data Summary
    with st.expander("📋 Ringkasan Data Terpilih", expanded=True):
        st.write(f"**Jumlah Provinsi:** {len(df)}")
        
        if 'provinsi' in df.columns:
            st.write(f"**Provinsi Terpilih:** {', '.join(df['provinsi'].head(10).tolist())}{'...' if len(df) > 10 else ''}")
        
        # Display sample data
        display_cols = []
        if 'provinsi' in df.columns:
            display_cols.append('provinsi')
        
        metric_cols = ['poverty_rate', 'unemp_avg', 'internet_s1', 'total_facilities']
        for col in metric_cols:
            if col in df.columns:
                display_cols.append(col)
        
        if display_cols:
            display_df = df[display_cols].copy()
            # Rename columns for better display
            col_names = {
                'provinsi': 'Provinsi',
                'poverty_rate': 'Kemiskinan (%)',
                'unemp_avg': 'Pengangguran (%)',
                'internet_s1': 'Internet S1+ (%)',
                'total_facilities': 'Fasilitas Pendidikan'
            }
            display_df = display_df.rename(columns=col_names)
            st.dataframe(display_df, use_container_width=True)
    
    # Visualisasi untuk metrik terpilih
    if selected_metric and selected_metric in df.columns:
        st.markdown(f"### 📊 Visualisasi {selected_metric_name}")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Bar chart untuk metrik terpilih
            fig = create_metric_visualization(
                df, 
                selected_metric, 
                f"{selected_metric_name} per Provinsi"
            )
            if fig:
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info(f"Tidak dapat membuat visualisasi untuk {selected_metric_name}")
        
        with col2:
            # Distribution histogram
            metric_data = df[selected_metric].dropna()
            if len(metric_data) > 0:
                fig = px.histogram(
                    metric_data,
                    nbins=15,
                    color_discrete_sequence=['#3B82F6'],
                    title=f"Distribusi {selected_metric_name}",
                    labels={'value': selected_metric_name, 'count': 'Jumlah Provinsi'}
                )
                fig.update_layout(height=400, showlegend=False)
                st.plotly_chart(fig, use_container_width=True)
    
    # Charts Row 1 - Fixed visualizations
    st.markdown("### 📈 Visualisasi Data Lainnya")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 🏆 10 Provinsi dengan Kemiskinan Tertinggi")
        if 'poverty_rate' in data['merged'].columns and 'provinsi' in data['merged'].columns:
            # Filter out NaN values
            poverty_data = data['merged'][['provinsi', 'poverty_rate']].dropna()
            
            if not poverty_data.empty:
                top_10 = poverty_data.nlargest(10, 'poverty_rate')
                
                fig = px.bar(
                    top_10,
                    x='poverty_rate',
                    y='provinsi',
                    orientation='h',
                    color='poverty_rate',
                    color_continuous_scale='Reds',
                    labels={'poverty_rate': 'Tingkat Kemiskinan (%)', 'provinsi': 'Provinsi'},
                    title="10 Provinsi dengan Tingkat Kemiskinan Tertinggi"
                )
                fig.update_layout(height=400, showlegend=False)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning("Data kemiskinan tidak tersedia")
        else:
            st.warning("Data kemiskinan tidak tersedia")
    
    with col2:
        st.markdown("#### 📊 Distribusi Tingkat Kemiskinan Nasional")
        if 'poverty_rate' in data['merged'].columns:
            poverty_data = data['merged']['poverty_rate'].dropna()
            
            if len(poverty_data) > 0:
                fig = px.histogram(
                    poverty_data,
                    x='poverty_rate',
                    nbins=20,
                    color_discrete_sequence=['#3B82F6'],
                    labels={'poverty_rate': 'Tingkat Kemiskinan (%)', 'count': 'Jumlah Provinsi'},
                    title="Distribusi Tingkat Kemiskinan Nasional"
                )
                fig.update_layout(height=400, showlegend=False)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning("Data kemiskinan tidak tersedia")
        else:
            st.warning("Data kemiskinan tidak tersedia")
    
    # Correlation visualization
    st.markdown("### 🔗 Hubungan Antar Variabel")
    
    # Select numeric columns for correlation
    numeric_cols = []
    possible_cols = ['poverty_rate', 'unemp_avg', 'internet_s1', 'total_facilities']
    
    for col in possible_cols:
        if col in df.columns:
            # Check if column has at least 2 non-NaN values
            if df[col].notna().sum() >= 2:
                numeric_cols.append(col)
    
    if len(numeric_cols) >= 2:
        # Calculate correlation
        corr_matrix = df[numeric_cols].dropna().corr()
        
        # Create heatmap
        fig = px.imshow(
            corr_matrix,
            text_auto=True,
            aspect="auto",
            color_continuous_scale='RdBu',
            title="Korelasi Antar Variabel",
            labels=dict(color="Koefisien Korelasi")
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Minimal 2 variabel numerik diperlukan untuk analisis korelasi")

def show_poverty_analysis(df: pd.DataFrame, selected_metric: str = None, selected_metric_name: str = None):
    """Show poverty-specific analysis"""
    
    st.markdown("<h2 class='sub-header'>📉 Analisis Tingkat Kemiskinan</h2>", unsafe_allow_html=True)
    
    if 'poverty_rate' not in df.columns:
        st.warning("⚠️ Data tingkat kemiskinan tidak tersedia dalam dataset.")
        # Show selected metric if available
        if selected_metric and selected_metric in df.columns:
            st.markdown(f"### 📊 Visualisasi Metrik Terpilih: **{selected_metric_name}**")
            fig = create_metric_visualization(df, selected_metric, f"{selected_metric_name} per Provinsi")
            if fig:
                st.plotly_chart(fig, use_container_width=True)
        return
    
    # Filter out NaN values
    poverty_data = df[['provinsi', 'poverty_rate']].dropna()
    
    if poverty_data.empty:
        st.warning("⚠️ Tidak ada data kemiskinan yang valid untuk dianalisis.")
        # Show selected metric if available
        if selected_metric and selected_metric in df.columns:
            st.markdown(f"### 📊 Visualisasi Metrik Terpilih: **{selected_metric_name}**")
            fig = create_metric_visualization(df, selected_metric, f"{selected_metric_name} per Provinsi")
            if fig:
                st.plotly_chart(fig, use_container_width=True)
        return
    
    # Highlight selected metric if different from poverty
    if selected_metric and selected_metric != 'poverty_rate' and selected_metric in df.columns:
        st.markdown(f"### 🎯 Metrik Terpilih: **{selected_metric_name}**")
        
        col1, col2 = st.columns(2)
        
        with col1:
            fig = create_metric_visualization(df, selected_metric, f"{selected_metric_name} per Provinsi")
            if fig:
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Statistics for selected metric
            metric_data = df[selected_metric].dropna()
            if len(metric_data) > 0:
                st.markdown(f"**Statistik {selected_metric_name}:**")
                
                stats_df = pd.DataFrame({
                    'Statistik': ['Rata-rata', 'Maksimum', 'Minimum', 'Standar Deviasi'],
                    'Nilai': [
                        f"{metric_data.mean():.1f}{'%' if selected_metric in ['poverty_rate', 'unemp_avg', 'internet_s1'] else ''}",
                        f"{metric_data.max():.1f}{'%' if selected_metric in ['poverty_rate', 'unemp_avg', 'internet_s1'] else ''}",
                        f"{metric_data.min():.1f}{'%' if selected_metric in ['poverty_rate', 'unemp_avg', 'internet_s1'] else ''}",
                        f"{metric_data.std():.1f}{'%' if selected_metric in ['poverty_rate', 'unemp_avg', 'internet_s1'] else ''}"
                    ]
                })
                st.dataframe(stats_df, use_container_width=True, hide_index=True)
        
        st.markdown("---")
    
    # Poverty statistics
    st.markdown("### 📊 Statistik Kemiskinan")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        avg_poverty = poverty_data['poverty_rate'].mean()
        st.metric("Rata-rata", f"{avg_poverty:.1f}%")
    
    with col2:
        max_poverty = poverty_data['poverty_rate'].max()
        max_province = poverty_data.loc[poverty_data['poverty_rate'].idxmax(), 'provinsi']
        st.metric("Maksimum", f"{max_poverty:.1f}%", delta=f"{max_province}")
    
    with col3:
        min_poverty = poverty_data['poverty_rate'].min()
        min_province = poverty_data.loc[poverty_data['poverty_rate'].idxmin(), 'provinsi']
        st.metric("Minimum", f"{min_poverty:.1f}%", delta=f"{min_province}")
    
    with col4:
        median_poverty = poverty_data['poverty_rate'].median()
        st.metric("Median", f"{median_poverty:.1f}%")
    
    # Poverty visualization
    st.markdown("### 📈 Visualisasi Data Kemiskinan")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Bar chart
        fig = px.bar(
            poverty_data.sort_values('poverty_rate', ascending=False),
            x='provinsi',
            y='poverty_rate',
            color='poverty_rate',
            color_continuous_scale='Reds',
            title="Tingkat Kemiskinan per Provinsi",
            labels={'poverty_rate': 'Tingkat Kemiskinan (%)', 'provinsi': 'Provinsi'}
        )
        fig.update_layout(xaxis_tickangle=45, height=400, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Box plot
        fig = px.box(
            poverty_data,
            y='poverty_rate',
            title="Distribusi Tingkat Kemiskinan",
            points="all",
            labels={'poverty_rate': 'Tingkat Kemiskinan (%)'}
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # Poverty categories
    st.markdown("### 🏷️ Kategori Tingkat Kemiskinan")
    
    # Define categories
    poverty_data_copy = poverty_data.copy()
    poverty_data_copy['kategori_kemiskinan'] = pd.cut(
        poverty_data_copy['poverty_rate'],
        bins=[0, 5, 10, 15, 100],
        labels=['Rendah (<5%)', 'Sedang (5-10%)', 'Tinggi (10-15%)', 'Sangat Tinggi (>15%)']
    )
    
    category_counts = poverty_data_copy['kategori_kemiskinan'].value_counts().reset_index()
    category_counts.columns = ['Kategori', 'Jumlah Provinsi']
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        fig = px.pie(
            category_counts,
            values='Jumlah Provinsi',
            names='Kategori',
            color_discrete_sequence=px.colors.sequential.Reds,
            title="Distribusi Kategori Kemiskinan"
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.dataframe(category_counts, height=400)
    
    # Detailed table
    with st.expander("📋 Tabel Detail Kemiskinan per Provinsi"):
        display_df = poverty_data.sort_values('poverty_rate', ascending=False)
        display_df = display_df.rename(columns={
            'provinsi': 'Provinsi',
            'poverty_rate': 'Tingkat Kemiskinan (%)'
        })
        display_df['Tingkat Kemiskinan (%)'] = display_df['Tingkat Kemiskinan (%)'].round(1)
        st.dataframe(display_df, use_container_width=True)
    
    # Correlation with selected metric
    if selected_metric and selected_metric != 'poverty_rate' and selected_metric in df.columns:
        st.markdown(f"### 🔗 Hubungan Kemiskinan dengan {selected_metric_name}")
        
        combined_data = df[['poverty_rate', selected_metric]].dropna()
        
        if len(combined_data) >= 3:
            col1, col2 = st.columns(2)
            
            with col1:
                # Scatter plot
                fig = px.scatter(
                    df,
                    x=selected_metric,
                    y='poverty_rate',
                    hover_name='provinsi' if 'provinsi' in df.columns else None,
                    title=f"Hubungan {selected_metric_name} dengan Kemiskinan",
                    labels={
                        selected_metric: selected_metric_name,
                        'poverty_rate': 'Tingkat Kemiskinan (%)'
                    }
                )
                
                # Add trendline
                z = np.polyfit(combined_data[selected_metric], combined_data['poverty_rate'], 1)
                p = np.poly1d(z)
                x_line = np.linspace(
                    combined_data[selected_metric].min(),
                    combined_data[selected_metric].max(),
                    100
                )
                fig.add_trace(go.Scatter(
                    x=x_line, 
                    y=p(x_line), 
                    mode='lines', 
                    name='Trendline', 
                    line=dict(color='red', dash='dash')
                ))
                
                fig.update_layout(height=400)
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                # Calculate correlation
                correlation = combined_data.corr().iloc[0, 1]
                
                st.metric(
                    f"Korelasi {selected_metric_name} - Kemiskinan",
                    f"{correlation:.3f}",
                    delta="Positif" if correlation > 0 else "Negatif",
                    delta_color="normal" if correlation > 0 else "inverse"
                )
                
                # Interpretation
                st.info(f"""
                **Interpretasi Korelasi ({correlation:.3f}):**
                
                {'✅ **Korelasi negatif kuat**: Semakin tinggi ' + selected_metric_name.lower() + ', semakin rendah kemiskinan' if correlation < -0.5 else 
                 '⚠️ **Korelasi negatif lemah**: Ada kecenderungan terbalik' if correlation < 0 else 
                 'ℹ️ **Tidak ada korelasi**: Tidak ada hubungan yang jelas' if abs(correlation) < 0.3 else
                 '⚠️ **Korelasi positif**: Semakin tinggi ' + selected_metric_name.lower() + ', semakin tinggi kemiskinan'}
                """)

def show_education_analysis(df: pd.DataFrame, selected_metric: str = None, selected_metric_name: str = None):
    """Show education-specific analysis"""
    
    st.markdown("<h2 class='sub-header'>🏫 Analisis Fasilitas Pendidikan</h2>", unsafe_allow_html=True)
    
    # Check for education columns
    education_cols = ['sd_count', 'smp_count', 'smu_count', 'smk_count', 'pt_count', 'total_facilities']
    available_cols = [col for col in education_cols if col in df.columns]
    
    if not available_cols:
        st.warning("⚠️ Data fasilitas pendidikan tidak tersedia.")
        # Show selected metric if available
        if selected_metric and selected_metric in df.columns:
            st.markdown(f"### 📊 Visualisasi Metrik Terpilih: **{selected_metric_name}**")
            fig = create_metric_visualization(df, selected_metric, f"{selected_metric_name} per Provinsi")
            if fig:
                st.plotly_chart(fig, use_container_width=True)
        return
    
    # Highlight selected metric
    if selected_metric and selected_metric in df.columns:
        st.markdown(f"### 🎯 Metrik Terpilih: **{selected_metric_name}**")
        
        col1, col2 = st.columns(2)
        
        with col1:
            fig = create_metric_visualization(df, selected_metric, f"{selected_metric_name} per Provinsi")
            if fig:
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Statistics for selected metric
            metric_data = df[selected_metric].dropna()
            if len(metric_data) > 0:
                st.markdown(f"**Statistik {selected_metric_name}:**")
                col_stats1, col_stats2 = st.columns(2)
                
                with col_stats1:
                    st.metric("Rata-rata", f"{metric_data.mean():.1f}")
                    st.metric("Maksimum", f"{metric_data.max():.1f}")
                
                with col_stats2:
                    st.metric("Minimum", f"{metric_data.min():.1f}")
                    st.metric("Standar Deviasi", f"{metric_data.std():.1f}")
        
        st.markdown("---")
    
    # Education statistics
    st.markdown("### 📊 Statistik Fasilitas Pendidikan")
    
    if 'total_facilities' in df.columns:
        total_facilities_data = df[['provinsi', 'total_facilities']].dropna()
        
        if not total_facilities_data.empty:
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                total = total_facilities_data['total_facilities'].sum()
                st.metric("Total Fasilitas", f"{int(total):,}")
            
            with col2:
                avg = total_facilities_data['total_facilities'].mean()
                st.metric("Rata-rata per Provinsi", f"{avg:.0f}")
            
            with col3:
                max_val = total_facilities_data['total_facilities'].max()
                max_province = total_facilities_data.loc[total_facilities_data['total_facilities'].idxmax(), 'provinsi']
                st.metric("Provinsi Terbanyak", f"{int(max_val):,}", delta=f"{max_province}")
            
            with col4:
                min_val = total_facilities_data['total_facilities'].min()
                min_province = total_facilities_data.loc[total_facilities_data['total_facilities'].idxmin(), 'provinsi']
                st.metric("Provinsi Tersedikit", f"{int(min_val):,}", delta=f"{min_province}")
    
    # Education visualization
    st.markdown("### 📈 Visualisasi Data Pendidikan")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Stacked bar chart of education facilities
        facility_cols = ['sd_count', 'smp_count', 'smu_count', 'smk_count', 'pt_count']
        existing_facility_cols = [col for col in facility_cols if col in df.columns]
        
        if existing_facility_cols and 'provinsi' in df.columns:
            # Create melted dataframe
            facility_data = df[['provinsi'] + existing_facility_cols].dropna()
            
            if not facility_data.empty:
                facility_df = facility_data.melt(
                    id_vars=['provinsi'],
                    value_vars=existing_facility_cols,
                    var_name='Jenis Sekolah',
                    value_name='Jumlah'
                )
                
                # Translate facility names
                facility_names = {
                    'sd_count': 'SD',
                    'smp_count': 'SMP',
                    'smu_count': 'SMA',
                    'smk_count': 'SMK',
                    'pt_count': 'Perguruan Tinggi'
                }
                facility_df['Jenis Sekolah'] = facility_df['Jenis Sekolah'].map(facility_names)
                
                # Sort by total facilities
                province_totals = facility_df.groupby('provinsi')['Jumlah'].sum().sort_values(ascending=False)
                top_provinces = province_totals.head(10).index.tolist()
                facility_df_top = facility_df[facility_df['provinsi'].isin(top_provinces)]
                
                fig = px.bar(
                    facility_df_top,
                    x='provinsi',
                    y='Jumlah',
                    color='Jenis Sekolah',
                    title="Distribusi Fasilitas Pendidikan per Jenis (Top 10 Provinsi)",
                    barmode='stack'
                )
                fig.update_layout(xaxis_tickangle=45, height=400)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Tidak ada data fasilitas yang valid")
        else:
            st.info("Data fasilitas pendidikan tidak tersedia")
    
    with col2:
        # Total facilities bar chart
        if 'total_facilities' in df.columns and 'provinsi' in df.columns:
            total_data = df[['provinsi', 'total_facilities']].dropna()
            
            if not total_data.empty:
                # Get top 15 provinces
                top_data = total_data.sort_values('total_facilities', ascending=False).head(15)
                
                fig = px.bar(
                    top_data,
                    x='provinsi',
                    y='total_facilities',
                    color='total_facilities',
                    color_continuous_scale='Blues',
                    title="Total Fasilitas Pendidikan per Provinsi (Top 15)"
                )
                fig.update_layout(xaxis_tickangle=45, height=400, showlegend=False)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Tidak ada data total fasilitas yang valid")
        else:
            st.info("Data total fasilitas tidak tersedia")
    
    # Education vs Poverty correlation
    if 'poverty_rate' in df.columns and 'total_facilities' in df.columns:
        st.markdown("### 🔗 Hubungan Fasilitas Pendidikan dan Kemiskinan")
        
        correlation_data = df[['provinsi', 'total_facilities', 'poverty_rate']].dropna()
        
        if len(correlation_data) >= 3:
            col1, col2 = st.columns(2)
            
            with col1:
                # Scatter plot
                fig = px.scatter(
                    correlation_data,
                    x='total_facilities',
                    y='poverty_rate',
                    size='total_facilities',
                    color='poverty_rate',
                    hover_name='provinsi',
                    title="Fasilitas Pendidikan vs Tingkat Kemiskinan",
                    labels={
                        'total_facilities': 'Total Fasilitas Pendidikan',
                        'poverty_rate': 'Tingkat Kemiskinan (%)'
                    }
                )
                
                # Add trendline if enough data points
                if len(correlation_data) > 2:
                    z = np.polyfit(correlation_data['total_facilities'], correlation_data['poverty_rate'], 1)
                    p = np.poly1d(z)
                    x_line = np.linspace(
                        correlation_data['total_facilities'].min(),
                        correlation_data['total_facilities'].max(),
                        100
                    )
                    fig.add_trace(go.Scatter(
                        x=x_line, 
                        y=p(x_line), 
                        mode='lines', 
                        name='Trendline', 
                        line=dict(color='red', dash='dash')
                    ))
                
                fig.update_layout(height=400)
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                # Calculate correlation
                correlation = correlation_data[['total_facilities', 'poverty_rate']].corr().iloc[0, 1]
                
                st.metric(
                    "Korelasi Fasilitas Pendidikan - Kemiskinan",
                    f"{correlation:.3f}",
                    delta="Negatif" if correlation < 0 else "Positif",
                    delta_color="inverse" if correlation < 0 else "normal"
                )
                
                st.info("""
                **Interpretasi Korelasi:**
                - **Negatif kuat (< -0.5)**: Semakin banyak fasilitas pendidikan, semakin rendah kemiskinan
                - **Negatif lemah (-0.1 sampai -0.5)**: Ada hubungan terbalik yang lemah
                - **Mendekati 0 (-0.1 sampai 0.1)**: Tidak ada hubungan yang jelas
                - **Positif (> 0.1)**: Hubungan searah
                """)
                
                # Show correlation explanation
                if correlation < -0.5:
                    st.success("✅ **Korelasi negatif kuat**: Investasi pendidikan berhubungan dengan penurunan kemiskinan")
                elif correlation < 0:
                    st.info("ℹ️ **Korelasi negatif lemah**: Ada indikasi hubungan antara pendidikan dan penurunan kemiskinan")
                elif correlation < 0.1:
                    st.warning("⚠️ **Tidak ada korelasi signifikan**: Pendidikan dan kemiskinan tidak menunjukkan hubungan yang jelas")
                else:
                    st.error("❌ **Korelasi positif**: Temuan tidak biasa, perlu investigasi lebih lanjut")
        else:
            st.info("Data tidak cukup untuk analisis korelasi (minimal 3 data point)")
    
    # Correlation with selected metric
    if selected_metric and selected_metric != 'total_facilities' and selected_metric in df.columns:
        if 'total_facilities' in df.columns:
            st.markdown(f"### 🔗 Hubungan Fasilitas Pendidikan dengan {selected_metric_name}")
            
            combined_data = df[['total_facilities', selected_metric]].dropna()
            
            if len(combined_data) >= 3:
                correlation = combined_data.corr().iloc[0, 1]
                
                col1, col2 = st.columns(2)
                
                with col1:
                    # Scatter plot
                    fig = px.scatter(
                        df,
                        x='total_facilities',
                        y=selected_metric,
                        hover_name='provinsi' if 'provinsi' in df.columns else None,
                        title=f"Hubungan Fasilitas Pendidikan dengan {selected_metric_name}",
                        labels={
                            'total_facilities': 'Total Fasilitas Pendidikan',
                            selected_metric: selected_metric_name
                        }
                    )
                    
                    # Add trendline
                    z = np.polyfit(combined_data['total_facilities'], combined_data[selected_metric], 1)
                    p = np.poly1d(z)
                    x_line = np.linspace(
                        combined_data['total_facilities'].min(),
                        combined_data['total_facilities'].max(),
                        100
                    )
                    fig.add_trace(go.Scatter(
                        x=x_line, 
                        y=p(x_line), 
                        mode='lines', 
                        name='Trendline', 
                        line=dict(color='red', dash='dash')
                    ))
                    
                    fig.update_layout(height=400)
                    st.plotly_chart(fig, use_container_width=True)
                
                with col2:
                    st.metric(
                        f"Korelasi Fasilitas Pendidikan - {selected_metric_name}",
                        f"{correlation:.3f}",
                        delta="Positif" if correlation > 0 else "Negatif",
                        delta_color="normal" if correlation > 0 else "inverse"
                    )
                    
                    st.info(f"""
                    **Interpretasi Korelasi ({correlation:.3f}):**
                    {'✅ **Korelasi positif kuat**: Semakin banyak fasilitas pendidikan, semakin tinggi ' + selected_metric_name.lower() if correlation > 0.5 else 
                     '⚠️ **Korelasi positif lemah**: Ada kecenderungan searah' if correlation > 0.1 else 
                     'ℹ️ **Tidak ada korelasi**: Tidak ada hubungan yang jelas' if correlation > -0.1 else
                     '⚠️ **Korelasi negatif**: Semakin banyak fasilitas pendidikan, semakin rendah ' + selected_metric_name.lower()}
                    """)

def show_digital_analysis(df: pd.DataFrame, selected_metric: str = None, selected_metric_name: str = None):
    """Show digital divide analysis"""
    
    st.markdown("<h2 class='sub-header'>🌐 Analisis Kesenjangan Digital</h2>", unsafe_allow_html=True)
    
    if 'internet_s1' not in df.columns:
        st.warning("⚠️ Data akses internet tidak tersedia.")
        # Show selected metric if available
        if selected_metric and selected_metric in df.columns:
            st.markdown(f"### 📊 Visualisasi Metrik Terpilih: **{selected_metric_name}**")
            fig = create_metric_visualization(df, selected_metric, f"{selected_metric_name} per Provinsi")
            if fig:
                st.plotly_chart(fig, use_container_width=True)
        return
    
    # Highlight selected metric if different from internet_s1
    if selected_metric and selected_metric != 'internet_s1' and selected_metric in df.columns:
        st.markdown(f"### 🎯 Metrik Terpilih: **{selected_metric_name}**")
        
        col1, col2 = st.columns(2)
        
        with col1:
            fig = create_metric_visualization(df, selected_metric, f"{selected_metric_name} per Provinsi")
            if fig:
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Statistics for selected metric
            metric_data = df[selected_metric].dropna()
            if len(metric_data) > 0:
                st.markdown(f"**Statistik {selected_metric_name}:**")
                
                stats_df = pd.DataFrame({
                    'Statistik': ['Rata-rata', 'Maksimum', 'Minimum', 'Standar Deviasi'],
                    'Nilai': [
                        f"{metric_data.mean():.1f}{'%' if selected_metric in ['poverty_rate', 'unemp_avg', 'internet_s1'] else ''}",
                        f"{metric_data.max():.1f}{'%' if selected_metric in ['poverty_rate', 'unemp_avg', 'internet_s1'] else ''}",
                        f"{metric_data.min():.1f}{'%' if selected_metric in ['poverty_rate', 'unemp_avg', 'internet_s1'] else ''}",
                        f"{metric_data.std():.1f}{'%' if selected_metric in ['poverty_rate', 'unemp_avg', 'internet_s1'] else ''}"
                    ]
                })
                st.dataframe(stats_df, use_container_width=True, hide_index=True)
        
        st.markdown("---")
    
    # Filter data
    internet_data = df[['provinsi', 'internet_s1']].dropna()
    
    if internet_data.empty:
        st.warning("⚠️ Tidak ada data akses internet yang valid.")
        return
    
    # Internet access statistics
    st.markdown("### 📊 Statistik Akses Internet")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        avg_internet = internet_data['internet_s1'].mean()
        st.metric("Rata-rata Akses Internet (S1+)", f"{avg_internet:.1f}%")
    
    with col2:
        max_internet = internet_data['internet_s1'].max()
        max_province = internet_data.loc[internet_data['internet_s1'].idxmax(), 'provinsi']
        st.metric("Akses Tertinggi", f"{max_internet:.1f}%", delta=f"{max_province}")
    
    with col3:
        min_internet = internet_data['internet_s1'].min()
        min_province = internet_data.loc[internet_data['internet_s1'].idxmin(), 'provinsi']
        st.metric("Akses Terendah", f"{min_internet:.1f}%", delta=f"{min_province}")
    
    with col4:
        digital_divide = max_internet - min_internet
        st.metric("Kesenjangan Digital", f"{digital_divide:.1f}%")
    
    # Digital divide visualization
    st.markdown("### 📈 Visualisasi Kesenjangan Digital")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Internet access by province
        fig = px.bar(
            internet_data.sort_values('internet_s1', ascending=False),
            x='provinsi',
            y='internet_s1',
            color='internet_s1',
            color_continuous_scale='Greens',
            title="Akses Internet Pendidikan Tinggi (S1+) per Provinsi"
        )
        fig.update_layout(xaxis_tickangle=45, height=400, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Internet vs Poverty
        if 'poverty_rate' in df.columns:
            combined_data = df[['provinsi', 'internet_s1', 'poverty_rate']].dropna()
            
            if len(combined_data) >= 3:
                fig = px.scatter(
                    combined_data,
                    x='internet_s1',
                    y='poverty_rate',
                    size='internet_s1',
                    color='poverty_rate',
                    hover_name='provinsi',
                    title="Akses Internet vs Tingkat Kemiskinan",
                    labels={
                        'internet_s1': 'Akses Internet S1+ (%)',
                        'poverty_rate': 'Tingkat Kemiskinan (%)'
                    }
                )
                
                # Add trendline
                z = np.polyfit(combined_data['internet_s1'], combined_data['poverty_rate'], 1)
                p = np.poly1d(z)
                x_line = np.linspace(combined_data['internet_s1'].min(), combined_data['internet_s1'].max(), 100)
                fig.add_trace(go.Scatter(
                    x=x_line, 
                    y=p(x_line), 
                    mode='lines', 
                    name='Trendline', 
                    line=dict(color='red', dash='dash')
                ))
                
                fig.update_layout(height=400)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Data tidak cukup untuk scatter plot")
        else:
            st.info("Data kemiskinan tidak tersedia untuk analisis korelasi")
    
    # Digital divide insights
    st.markdown("### 💡 Insight Kesenjangan Digital")
    
    if 'poverty_rate' in df.columns:
        # Calculate correlation
        combined_data = df[['internet_s1', 'poverty_rate']].dropna()
        
        if len(combined_data) >= 2:
            correlation = combined_data.corr().iloc[0, 1]
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric(
                    "Korelasi Internet - Kemiskinan",
                    f"{correlation:.3f}",
                    delta="Negatif" if correlation < 0 else "Positif",
                    delta_color="normal" if correlation < 0 else "inverse"
                )
            
            with col2:
                digital_gap = internet_data['internet_s1'].max() - internet_data['internet_s1'].min()
                gap_level = "Tinggi" if digital_gap > 20 else "Sedang" if digital_gap > 10 else "Rendah"
                st.metric(
                    "Kesenjangan Digital (Max-Min)",
                    f"{digital_gap:.1f}%",
                    delta=gap_level
                )
            
            # Analysis and recommendations
            st.info(f"""
            **Analisis Kesenjangan Digital:**
            
            {'✅ **Hubungan negatif kuat** ditemukan antara akses internet dan kemiskinan.' if correlation < -0.5 else 
             '⚠️ **Hubungan negatif lemah** ditemukan antara akses internet dan kemiskinan.' if correlation < 0 else 
             'ℹ️ **Tidak ada hubungan jelas** antara akses internet dan kemiskinan.' if abs(correlation) < 0.3 else
             '⚠️ **Hubungan positif** ditemukan antara akses internet dan kemiskinan.'}
            
            **Rekomendasi Kebijakan:**
            1. **Perluas infrastruktur internet** ke daerah dengan akses rendah
            2. **Program pelatihan literasi digital** untuk masyarakat
            3. **Subsidi perangkat digital** untuk keluarga miskin
            4. **Kampanye edukasi** tentang manfaat internet
            """)
            
            # Top and bottom provinces
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### 🏆 Provinsi dengan Akses Internet Tertinggi")
                top_5 = internet_data.nlargest(5, 'internet_s1')
                for i, (_, row) in enumerate(top_5.iterrows(), 1):
                    st.write(f"{i}. **{row['provinsi']}**: {row['internet_s1']:.1f}%")
            
            with col2:
                st.markdown("#### 📉 Provinsi dengan Akses Internet Terendah")
                bottom_5 = internet_data.nsmallest(5, 'internet_s1')
                for i, (_, row) in enumerate(bottom_5.iterrows(), 1):
                    st.write(f"{i}. **{row['provinsi']}**: {row['internet_s1']:.1f}%")
        else:
            st.warning("Data tidak cukup untuk analisis korelasi")
    else:
        st.info("Data kemiskinan tidak tersedia untuk analisis hubungan dengan akses internet")
    
    # Correlation with selected metric
    if selected_metric and selected_metric != 'internet_s1' and selected_metric in df.columns:
        st.markdown(f"### 🔗 Hubungan Akses Internet dengan {selected_metric_name}")
        
        combined_data = df[['internet_s1', selected_metric]].dropna()
        
        if len(combined_data) >= 3:
            correlation = combined_data.corr().iloc[0, 1]
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Scatter plot
                fig = px.scatter(
                    df,
                    x='internet_s1',
                    y=selected_metric,
                    hover_name='provinsi' if 'provinsi' in df.columns else None,
                    title=f"Hubungan Akses Internet dengan {selected_metric_name}",
                    labels={
                        'internet_s1': 'Akses Internet S1+ (%)',
                        selected_metric: selected_metric_name
                    }
                )
                
                # Add trendline
                z = np.polyfit(combined_data['internet_s1'], combined_data[selected_metric], 1)
                p = np.poly1d(z)
                x_line = np.linspace(
                    combined_data['internet_s1'].min(),
                    combined_data['internet_s1'].max(),
                    100
                )
                fig.add_trace(go.Scatter(
                    x=x_line, 
                    y=p(x_line), 
                    mode='lines', 
                    name='Trendline', 
                    line=dict(color='red', dash='dash')
                ))
                
                fig.update_layout(height=400)
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.metric(
                    f"Korelasi Akses Internet - {selected_metric_name}",
                    f"{correlation:.3f}",
                    delta="Positif" if correlation > 0 else "Negatif",
                    delta_color="normal" if correlation > 0 else "inverse"
                )
                
                st.info(f"""
                **Interpretasi Korelasi ({correlation:.3f}):**
                {'✅ **Korelasi positif kuat**: Semakin tinggi akses internet, semakin tinggi ' + selected_metric_name.lower() if correlation > 0.5 else 
                 '⚠️ **Korelasi positif lemah**: Ada kecenderungan searah' if correlation > 0.1 else 
                 'ℹ️ **Tidak ada korelasi**: Tidak ada hubungan yang jelas' if correlation > -0.1 else
                 '⚠️ **Korelasi negatif**: Semakin tinggi akses internet, semakin rendah ' + selected_metric_name.lower()}
                """)

def show_employment_analysis(df: pd.DataFrame, selected_metric: str = None, selected_metric_name: str = None):
    """Show employment analysis"""
    
    st.markdown("<h2 class='sub-header'>💼 Analisis Ketenagakerjaan</h2>", unsafe_allow_html=True)
    
    if 'unemp_avg' not in df.columns:
        st.warning("⚠️ Data pengangguran tidak tersedia.")
        # Show selected metric if available
        if selected_metric and selected_metric in df.columns:
            st.markdown(f"### 📊 Visualisasi Metrik Terpilih: **{selected_metric_name}**")
            fig = create_metric_visualization(df, selected_metric, f"{selected_metric_name} per Provinsi")
            if fig:
                st.plotly_chart(fig, use_container_width=True)
        return
    
    # Highlight selected metric if different from unemployment
    if selected_metric and selected_metric != 'unemp_avg' and selected_metric in df.columns:
        st.markdown(f"### 🎯 Metrik Terpilih: **{selected_metric_name}**")
        
        col1, col2 = st.columns(2)
        
        with col1:
            fig = create_metric_visualization(df, selected_metric, f"{selected_metric_name} per Provinsi")
            if fig:
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Statistics for selected metric
            metric_data = df[selected_metric].dropna()
            if len(metric_data) > 0:
                st.markdown(f"**Statistik {selected_metric_name}:**")
                
                stats_df = pd.DataFrame({
                    'Statistik': ['Rata-rata', 'Maksimum', 'Minimum', 'Standar Deviasi'],
                    'Nilai': [
                        f"{metric_data.mean():.1f}{'%' if selected_metric in ['poverty_rate', 'unemp_avg', 'internet_s1'] else ''}",
                        f"{metric_data.max():.1f}{'%' if selected_metric in ['poverty_rate', 'unemp_avg', 'internet_s1'] else ''}",
                        f"{metric_data.min():.1f}{'%' if selected_metric in ['poverty_rate', 'unemp_avg', 'internet_s1'] else ''}",
                        f"{metric_data.std():.1f}{'%' if selected_metric in ['poverty_rate', 'unemp_avg', 'internet_s1'] else ''}"
                    ]
                })
                st.dataframe(stats_df, use_container_width=True, hide_index=True)
        
        st.markdown("---")
    
    # Filter data
    employment_data = df[['provinsi', 'unemp_avg']].dropna()
    
    if employment_data.empty:
        st.warning("⚠️ Tidak ada data pengangguran yang valid.")
        return
    
    # Employment statistics
    st.markdown("### 📊 Statistik Pengangguran")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        avg_unemp = employment_data['unemp_avg'].mean()
        st.metric("Rata-rata Pengangguran", f"{avg_unemp:.1f}%")
    
    with col2:
        max_unemp = employment_data['unemp_avg'].max()
        max_province = employment_data.loc[employment_data['unemp_avg'].idxmax(), 'provinsi']
        st.metric("Tingkat Tertinggi", f"{max_unemp:.1f}%", delta=f"{max_province}")
    
    with col3:
        min_unemp = employment_data['unemp_avg'].min()
        min_province = employment_data.loc[employment_data['unemp_avg'].idxmin(), 'provinsi']
        st.metric("Tingkat Terendah", f"{min_unemp:.1f}%", delta=f"{min_province}")
    
    with col4:
        unemp_range = max_unemp - min_unemp
        st.metric("Rentang", f"{unemp_range:.1f}%")
    
    # Employment visualization
    st.markdown("### 📈 Visualisasi Data Ketenagakerjaan")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Unemployment by province
        fig = px.bar(
            employment_data.sort_values('unemp_avg', ascending=False),
            x='provinsi',
            y='unemp_avg',
            color='unemp_avg',
            color_continuous_scale='Oranges',
            title="Tingkat Pengangguran Rata-rata per Provinsi"
        )
        fig.update_layout(xaxis_tickangle=45, height=400, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Unemployment vs Poverty
        if 'poverty_rate' in df.columns:
            combined_data = df[['provinsi', 'unemp_avg', 'poverty_rate']].dropna()
            
            if len(combined_data) >= 3:
                fig = px.scatter(
                    combined_data,
                    x='unemp_avg',
                    y='poverty_rate',
                    size='unemp_avg',
                    color='poverty_rate',
                    hover_name='provinsi',
                    title="Pengangguran vs Tingkat Kemiskinan",
                    labels={
                        'unemp_avg': 'Tingkat Pengangguran (%)',
                        'poverty_rate': 'Tingkat Kemiskinan (%)'
                    }
                )
                
                # Add trendline
                z = np.polyfit(combined_data['unemp_avg'], combined_data['poverty_rate'], 1)
                p = np.poly1d(z)
                x_line = np.linspace(combined_data['unemp_avg'].min(), combined_data['unemp_avg'].max(), 100)
                fig.add_trace(go.Scatter(
                    x=x_line, 
                    y=p(x_line), 
                    mode='lines', 
                    name='Trendline', 
                    line=dict(color='red', dash='dash')
                ))
                
                fig.update_layout(height=400)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Data tidak cukup untuk scatter plot")
        else:
            st.info("Data kemiskinan tidak tersedia untuk analisis korelasi")
    
    # Employment insights
    st.markdown("### 📊 Kategori Tingkat Pengangguran")
    
    # Define categories
    employment_data_copy = employment_data.copy()
    employment_data_copy['kategori_pengangguran'] = pd.cut(
        employment_data_copy['unemp_avg'],
        bins=[0, 3, 6, 10, 100],
        labels=['Rendah (<3%)', 'Sedang (3-6%)', 'Tinggi (6-10%)', 'Sangat Tinggi (>10%)']
    )
    
    unemployment_counts = employment_data_copy['kategori_pengangguran'].value_counts().reset_index()
    unemployment_counts.columns = ['Kategori', 'Jumlah Provinsi']
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        fig = px.pie(
            unemployment_counts,
            values='Jumlah Provinsi',
            names='Kategori',
            color_discrete_sequence=px.colors.sequential.Oranges,
            title="Distribusi Kategori Pengangguran"
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.dataframe(unemployment_counts, height=400)
    
    # Correlation analysis with selected metric
    if selected_metric and selected_metric != 'unemp_avg' and selected_metric in df.columns:
        st.markdown(f"### 🔗 Hubungan Pengangguran dengan {selected_metric_name}")
        
        combined_data = df[['unemp_avg', selected_metric]].dropna()
        
        if len(combined_data) >= 3:
            correlation = combined_data.corr().iloc[0, 1]
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Scatter plot
                fig = px.scatter(
                    df,
                    x='unemp_avg',
                    y=selected_metric,
                    hover_name='provinsi' if 'provinsi' in df.columns else None,
                    title=f"Hubungan Pengangguran dengan {selected_metric_name}",
                    labels={
                        'unemp_avg': 'Tingkat Pengangguran (%)',
                        selected_metric: selected_metric_name
                    }
                )
                
                # Add trendline
                z = np.polyfit(combined_data['unemp_avg'], combined_data[selected_metric], 1)
                p = np.poly1d(z)
                x_line = np.linspace(
                    combined_data['unemp_avg'].min(),
                    combined_data['unemp_avg'].max(),
                    100
                )
                fig.add_trace(go.Scatter(
                    x=x_line, 
                    y=p(x_line), 
                    mode='lines', 
                    name='Trendline', 
                    line=dict(color='red', dash='dash')
                ))
                
                fig.update_layout(height=400)
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.metric(
                    f"Korelasi Pengangguran - {selected_metric_name}",
                    f"{correlation:.3f}",
                    delta="Positif" if correlation > 0 else "Negatif",
                    delta_color="normal" if correlation > 0 else "inverse"
                )
                
                st.info(f"""
                **Interpretasi Korelasi ({correlation:.3f}):**
                {'✅ **Korelasi positif kuat**: Semakin tinggi pengangguran, semakin tinggi ' + selected_metric_name.lower() if correlation > 0.5 else 
                 '⚠️ **Korelasi positif lemah**: Ada kecenderungan searah' if correlation > 0.1 else 
                 'ℹ️ **Tidak ada korelasi**: Tidak ada hubungan yang jelas' if correlation > -0.1 else
                 '⚠️ **Korelasi negatif**: Semakin tinggi pengangguran, semakin rendah ' + selected_metric_name.lower()}
                """)

def show_correlation_analysis(df: pd.DataFrame, selected_metric: str = None, selected_metric_name: str = None):
    """Show correlation analysis between variables"""
    
    st.markdown("<h2 class='sub-header'>🔗 Analisis Korelasi Multivariabel</h2>", unsafe_allow_html=True)
    
    # Highlight selected metric
    if selected_metric and selected_metric in df.columns:
        st.markdown(f"### 🎯 Metrik Terpilih dalam Analisis Korelasi: **{selected_metric_name}**")
        
        # Show statistics for selected metric
        metric_data = df[selected_metric].dropna()
        if len(metric_data) > 0:
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Rata-rata", f"{metric_data.mean():.1f}")
            
            with col2:
                st.metric("Standar Deviasi", f"{metric_data.std():.1f}")
            
            with col3:
                st.metric("Koefisien Variasi", f"{(metric_data.std() / metric_data.mean() * 100):.1f}%")
        
        st.markdown("---")
    
    # Select numeric columns for correlation
    numeric_cols = []
    possible_cols = ['poverty_rate', 'unemp_avg', 'internet_s1', 'total_facilities', 
                     'sd_count', 'smp_count', 'smu_count', 'smk_count', 'pt_count']
    
    # Include selected metric if not already in list
    if selected_metric and selected_metric not in possible_cols and selected_metric in df.columns:
        possible_cols.append(selected_metric)
    
    for col in possible_cols:
        if col in df.columns:
            # Check if column has at least 2 non-NaN values
            if df[col].notna().sum() >= 2:
                numeric_cols.append(col)
    
    if len(numeric_cols) < 2:
        st.warning("⚠️ Data tidak cukup untuk analisis korelasi. Minimal 2 variabel numerik diperlukan.")
        st.write(f"Variabel numerik yang tersedia: {numeric_cols}")
        return
    
    # Filter dataframe to only include numeric columns and drop rows with NaN
    corr_df = df[numeric_cols].dropna()
    
    if len(corr_df) < 3:
        st.warning(f"⚠️ Terlalu sedikit data ({len(corr_df)} baris) untuk analisis korelasi yang valid.")
        return
    
    # Correlation matrix
    corr_matrix = corr_df.corr()
    
    # Rename columns for display
    display_names = {
        'poverty_rate': 'Kemiskinan',
        'unemp_avg': 'Pengangguran',
        'internet_s1': 'Internet S1+',
        'total_facilities': 'Fasilitas Total',
        'sd_count': 'SD',
        'smp_count': 'SMP',
        'smu_count': 'SMA',
        'smk_count': 'SMK',
        'pt_count': 'PT'
    }
    
    # Add selected metric to display names if not already there
    if selected_metric and selected_metric not in display_names:
        display_names[selected_metric] = selected_metric_name or selected_metric.replace('_', ' ').title()
    
    corr_matrix_display = corr_matrix.copy()
    corr_matrix_display.index = [display_names.get(col, col) for col in corr_matrix_display.index]
    corr_matrix_display.columns = [display_names.get(col, col) for col in corr_matrix_display.columns]
    
    st.markdown("### 🔥 Heatmap Korelasi")
    
    # Heatmap
    fig = px.imshow(
        corr_matrix,
        text_auto=True,
        aspect="auto",
        color_continuous_scale='RdBu',
        title="Heatmap Korelasi Antar Variabel",
        labels=dict(color="Koefisien Korelasi"),
        zmin=-1,
        zmax=1
    )
    fig.update_layout(height=500)
    st.plotly_chart(fig, use_container_width=True)
    
    # Display correlation matrix as table
    with st.expander("📋 Tabel Matriks Korelasi", expanded=False):
        st.dataframe(corr_matrix_display.style.background_gradient(cmap='RdBu', vmin=-1, vmax=1).format("{:.3f}"))
    
    # Key correlations - especially with selected metric
    st.markdown("### 📌 Korelasi Penting")
    
    # Find top correlations
    correlations = []
    for i in range(len(corr_matrix.columns)):
        for j in range(i+1, len(corr_matrix.columns)):
            corr_value = corr_matrix.iloc[i, j]
            if not np.isnan(corr_value):
                correlations.append({
                    'var1': corr_matrix.columns[i],
                    'var2': corr_matrix.columns[j],
                    'correlation': corr_value
                })
    
    # Sort by absolute correlation
    correlations.sort(key=lambda x: abs(x['correlation']), reverse=True)
    
    if not correlations:
        st.info("Tidak ditemukan korelasi yang signifikan")
        return
    
    # Highlight correlations involving selected metric
    if selected_metric:
        st.markdown(f"#### 🔍 Korelasi dengan {selected_metric_name}")
        
        selected_correlations = [c for c in correlations if selected_metric in [c['var1'], c['var2']]]
        
        if selected_correlations:
            for corr in selected_correlations[:3]:  # Show top 3 correlations
                var1_name = display_names.get(corr['var1'], corr['var1'])
                var2_name = display_names.get(corr['var2'], corr['var2'])
                
                # Determine which one is the selected metric
                if corr['var1'] == selected_metric:
                    other_var = var2_name
                else:
                    other_var = var1_name
                
                col1, col2, col3 = st.columns([2, 1, 2])
                
                with col1:
                    st.write(f"**{selected_metric_name}**")
                
                with col2:
                    correlation_value = corr['correlation']
                    # Color indicator
                    if abs(correlation_value) > 0.7:
                        color = "🟢" if correlation_value > 0 else "🔴"
                    elif abs(correlation_value) > 0.3:
                        color = "🟡" if correlation_value > 0 else "🟠"
                    else:
                        color = "⚪"
                    
                    correlation_text = f"{color} **{correlation_value:.3f}**"
                    
                    # Add strength indicator
                    if abs(correlation_value) > 0.7:
                        strength = " (Sangat Kuat)"
                    elif abs(correlation_value) > 0.3:
                        strength = " (Kuat)"
                    elif abs(correlation_value) > 0.1:
                        strength = " (Lemah)"
                    else:
                        strength = " (Sangat Lemah)"
                    
                    st.write(f"{correlation_text}{strength}")
                
                with col3:
                    st.write(f"**{other_var}**")
                
                # Interpretation
                if correlation_value > 0:
                    direction = "searah"
                    interpretation = f"{selected_metric_name} cenderung meningkat bersamaan dengan {other_var.lower()}"
                else:
                    direction = "berlawanan arah"
                    interpretation = f"{selected_metric_name} cenderung menurun ketika {other_var.lower()} meningkat"
                
                st.caption(f"Hubungan {direction}: {interpretation}")
                
                if corr != selected_correlations[-1] and corr != selected_correlations[2]:
                    st.markdown("---")
            
            st.markdown("---")
    
    # Display all top correlations
    st.write(f"**Korelasi terkuat secara umum:**")
    
    for i, corr in enumerate(correlations[:5]):
        # Skip if already shown in selected metric section
        if selected_metric and selected_metric in [corr['var1'], corr['var2']]:
            continue
        
        var1_name = display_names.get(corr['var1'], corr['var1'])
        var2_name = display_names.get(corr['var2'], corr['var2'])
        
        # Create columns for display
        col1, col2, col3 = st.columns([2, 1, 2])
        
        with col1:
            st.write(f"**{var1_name}**")
        
        with col2:
            correlation_value = corr['correlation']
            # Color indicator
            if abs(correlation_value) > 0.7:
                color = "🟢" if correlation_value > 0 else "🔴"
            elif abs(correlation_value) > 0.3:
                color = "🟡" if correlation_value > 0 else "🟠"
            else:
                color = "⚪"
            
            correlation_text = f"{color} **{correlation_value:.3f}**"
            
            # Add strength indicator
            if abs(correlation_value) > 0.7:
                strength = " (Sangat Kuat)"
            elif abs(correlation_value) > 0.3:
                strength = " (Kuat)"
            elif abs(correlation_value) > 0.1:
                strength = " (Lemah)"
            else:
                strength = " (Sangat Lemah)"
            
            st.write(f"{correlation_text}{strength}")
        
        with col3:
            st.write(f"**{var2_name}**")
        
        # Interpretation
        interpretation = ""
        if abs(correlation_value) > 0.7:
            strength = "sangat kuat"
        elif abs(correlation_value) > 0.3:
            strength = "kuat"
        elif abs(correlation_value) > 0.1:
            strength = "lemah"
        else:
            strength = "sangat lemah"
        
        if correlation_value > 0:
            direction = "searah (positif)"
        else:
            direction = "berlawanan arah (negatif)"
        
        st.caption(f"Hubungan {strength} dan {direction}")
        
        if i < min(4, len(correlations) - 1):
            st.markdown("---")
    
    # Scatter matrix
    if len(numeric_cols) >= 3:
        st.markdown("### 📊 Scatter Matrix")
        st.write("Scatter matrix menunjukkan hubungan antara berbagai variabel secara visual:")
        
        # Select up to 5 variables for scatter matrix
        scatter_vars = numeric_cols[:min(5, len(numeric_cols))]
        
        if len(scatter_vars) >= 3:
            scatter_df = corr_df[scatter_vars].copy()
            scatter_df.columns = [display_names.get(col, col) for col in scatter_df.columns]
            
            fig = px.scatter_matrix(
                scatter_df,
                dimensions=scatter_df.columns,
                title="Scatter Matrix: Hubungan Antar Variabel",
                height=600
            )
            fig.update_traces(diagonal_visible=False)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Minimal 3 variabel diperlukan untuk scatter matrix")
    
    # Statistical insights
    st.markdown("### 📈 Insight Statistik")
    
    # Find strongest positive and negative correlations
    if len(correlations) >= 2:
        positive_corrs = [c for c in correlations if c['correlation'] > 0]
        negative_corrs = [c for c in correlations if c['correlation'] < 0]
        
        col1, col2 = st.columns(2)
        
        with col1:
            if positive_corrs:
                strongest_positive = max(positive_corrs, key=lambda x: x['correlation'])
                var1 = display_names.get(strongest_positive['var1'], strongest_positive['var1'])
                var2 = display_names.get(strongest_positive['var2'], strongest_positive['var2'])
                
                st.info(f"**Korelasi positif terkuat:**")
                st.write(f"{var1} dan {var2}")
                st.write(f"Koefisien: **{strongest_positive['correlation']:.3f}**")
        
        with col2:
            if negative_corrs:
                strongest_negative = min(negative_corrs, key=lambda x: x['correlation'])
                var1 = display_names.get(strongest_negative['var1'], strongest_negative['var1'])
                var2 = display_names.get(strongest_negative['var2'], strongest_negative['var2'])
                
                st.info(f"**Korelasi negatif terkuat:**")
                st.write(f"{var1} dan {var2}")
                st.write(f"Koefisien: **{strongest_negative['correlation']:.3f}**")

def main():
    """Main function"""
    try:
        create_dashboard()
    except Exception as e:
        st.error(f"❌ Terjadi kesalahan dalam aplikasi: {str(e)}")
        st.info("""
        **Troubleshooting tips:**
        1. Pastikan file CSV berada di folder `data/`
        2. Cek format file CSV (harus UTF-8)
        3. Restart aplikasi Streamlit
        4. Jika error terus terjadi, coba hapus folder cache Streamlit
        """)
        st.write("Error details:", e)

if __name__ == "__main__":
    main()