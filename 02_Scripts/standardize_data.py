import geopandas as gpd
import pandas as pd
import os

# Paths
raw_data_path = '../01_Raw_Data'
output_folder = '../03_Processed_Data'
output_file = os.path.join(output_folder, 'Master_Coastal_Database.gpkg')

if not os.path.exists(output_folder):
    os.makedirs(output_folder)

all_layers = []

print(f"Searching for Shapefiles in: {os.path.abspath(raw_data_path)}")

for root, dirs, files in os.walk(raw_data_path):
    for file in files:
        if file.endswith(".shp"):
            file_path = os.path.join(root, file)
            print(f"Processing: {file}")
            
            try:
                gdf = gpd.read_file(file_path)
                
                # 1. Handle Feature Type (Mapping various names to one standard)
                if 'Feature_Na' in gdf.columns:
                    gdf['feature_type'] = gdf['Feature_Na']
                elif 'Label' in gdf.columns:
                    gdf['feature_type'] = gdf['Label']
                else:
                    # If it's a boundary file, label it as such
                    gdf['feature_type'] = 'Boundary/Area'

                # 2. Handle Year Extraction
                year_digits = "".join(filter(str.isdigit, file))
                gdf['data_year'] = year_digits if year_digits else "Unknown"
                gdf['source_file'] = file
                
                # 3. Handle Coordinate System (Standardization requirement)
                # [cite_start]Force to UTM Zone 43N for consistent measurement [cite: 28]
                if gdf.crs is None:
                    gdf.set_crs(epsg=32643, inplace=True)
                else:
                    gdf = gdf.to_crs(epsg=32643)

                # 4. Handle Length/Measurement (Traceability)
                # If 'Shape_Leng' is missing, we calculate it ourselves
                if 'Shape_Leng' in gdf.columns:
                    gdf['calc_length'] = gdf['Shape_Leng']
                else:
                    gdf['calc_length'] = gdf.geometry.length

                # Select only the columns we successfully created
                final_cols = ['feature_type', 'data_year', 'source_file', 'calc_length', 'geometry']
                all_layers.append(gdf[final_cols])
                
            except Exception as e:
                print(f"Skipping {file} due to error: {e}")

if not all_layers:
    print("ERROR: No valid data found.")
else:
    master_gdf = pd.concat(all_layers, ignore_index=True)
    master_gdf.to_file(output_file, driver="GPKG")
    print(f"\nSUCCESS! Created Master Database.")
    print(f"Location: {os.path.abspath(output_file)}")

from sqlalchemy import create_engine

# Database credentials (change these based on your PostGIS setup)
engine = create_engine('postgresql://postgres:postgres@localhost:5432/coastal_db')

# Upload the combined master database to PostGIS
master_gdf.to_postgis("master_coastal_data", engine, if_exists='replace', index=False)
print("Data successfully migrated to PostGIS Database!")