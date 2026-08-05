#!/usr/bin/env python3
"""
add_auth_to_pages.py
Automatically adds authentication checks to all page files
"""

import os
import re
from pathlib import Path

# Mapping of pages to required permissions
PAGE_PERMISSIONS = {
    "1__Inventory.py": "view_inventory",
    "2__Demand_Forecast.py": "view_forecast",
    "3__Pricing_Optimizer.py": "view_pricing",
    "4__Waste_Reduction.py": "view_waste",
    "5__Promotions.py": "view_promotions",
    "6__Suppliers.py": "view_suppliers",
    "7__Profit_Analytics.py": "view_analytics",
    "8__Sales.py": "view_sales",
    "9__Admin_Panel.py": "manage_users",  # Already has auth
}

AUTH_IMPORT = "from pages._auth_header import require_auth\n"
ST_CONFIG_PATTERN = r"st\.set_page_config\([^)]+\)"

def add_auth_to_file(filepath: Path, permission: str):
    """Add auth check to a single page file."""
    
    with open(filepath, 'r') as f:
        content = f.read()
    
    # Skip if already has auth
    if "require_auth" in content or "_auth_header" in content:
        print(f" {filepath.name} already has auth")
        return
    
    # Find imports section
    imports_end = content.find('\nst.set_page_config')
    if imports_end == -1:
        print(f" Could not find st.set_page_config in {filepath.name}")
        return
    
    # Find where to insert auth check (after set_page_config)
    config_match = re.search(ST_CONFIG_PATTERN, content)
    if not config_match:
        print(f" Could not parse st.set_page_config in {filepath.name}")
        return
    
    config_end = config_match.end()
    
    # Add import before set_page_config
    before_config = content[:imports_end]
    if AUTH_IMPORT.strip() not in before_config:
        before_config += "\n" + AUTH_IMPORT
    
    # Add auth check after set_page_config
    after_config = content[config_end:]
    
    auth_block = f"""

# ─── Auth Check ───────────────────────────────────────────────────────────────
user = require_auth("{permission}")
"""
    
    new_content = before_config + content[imports_end:config_end] + auth_block + after_config
    
    with open(filepath, 'w') as f:
        f.write(new_content)
    
    print(f" Added auth to {filepath.name}")

def main():
    pages_dir = Path("pages")
    
    if not pages_dir.exists():
        print("Error: pages/ directory not found")
        return
    
    print("Adding authentication to all pages...\n")
    
    for filename, permission in PAGE_PERMISSIONS.items():
        filepath = pages_dir / filename
        if filepath.exists():
            add_auth_to_file(filepath, permission)
        else:
            print(f"! {filename} not found, skipping")
    
    print("\n Done! All pages now have authentication checks.")
    print("\nNext steps:")
    print("1. Test each page by logging in with different roles")
    print("2. Verify permissions work correctly")
    print("3. Run: streamlit run Login.py")

if __name__ == "__main__":
    main()
