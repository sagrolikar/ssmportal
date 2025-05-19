import pandas as pd
import os

# Ensure the templates directory exists
os.makedirs('static/templates', exist_ok=True)

# Create regular fee template
def create_regular_fee_template():
    # Define the column names in Marathi
    columns = ['अ.क्र.', 'विद्यार्थाचे नाव', 'वर्ग', 'तुकडी', 'रोल नंबर', 'प्रवेश क्रमांक']
    
    # Create an empty DataFrame with these columns
    df = pd.DataFrame(columns=columns)
    
    # Add one example row
    df.loc[0] = [1, 'रमेश पाटील', '9', 'अ', '23', '9 अ-001']
    
    # Save to Excel
    df.to_excel('static/templates/regular_fee_template.xlsx', index=False)
    print("Regular fee template created successfully")

# Create package fee template
def create_package_fee_template():
    # Define the column names in Marathi
    columns = ['अ.क्र.', 'विद्यार्थाचे नाव', 'वर्ग', 'तुकडी', 'रोल नंबर', 'प्रवेश क्रमांक']
    
    # Create an empty DataFrame with these columns
    df = pd.DataFrame(columns=columns)
    
    # Add one example row
    df.loc[0] = [1, 'अनिल जाधव', '10', 'ब', '15', '10 ब-002']
    
    # Save to Excel
    df.to_excel('static/templates/package_fee_template.xlsx', index=False)
    print("Package fee template created successfully")

if __name__ == "__main__":
    try:
        create_regular_fee_template()
        create_package_fee_template()
        print("All templates created successfully")
    except Exception as e:
        print(f"Error creating templates: {e}")