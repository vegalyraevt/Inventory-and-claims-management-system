"""
Job Export Module for Inventory Management System

This module handles exporting job data to Excel spreadsheets with multiple worksheets
for different categories and comprehensive calculations.
"""

import os
import json
from datetime import datetime
try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
    from openpyxl.utils import get_column_letter
    from openpyxl.drawing.image import Image as OpenpyxlImage
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False

import shutil
from PIL import Image

def safe_float(value, default=0.0):
    """Safely convert a value to float, returning default if None or invalid"""
    if value is None:
        return default
    try:
        return float(value)
    except (ValueError, TypeError):
        return default

def create_image_folders(job_name, output_dir):
    """Create organized folder structure for images"""
    base_folder = os.path.join(output_dir, f"{job_name}_Images")
    main_folder = os.path.join(base_folder, "Main_Inventory")
    disposal_folder = os.path.join(base_folder, "Disposal_Items")
    repair_folder = os.path.join(base_folder, "Repair_Items")
    
    for folder in [base_folder, main_folder, disposal_folder, repair_folder]:
        os.makedirs(folder, exist_ok=True)
    
    return base_folder, main_folder, disposal_folder, repair_folder

def copy_item_images(item, item_folder, item_name, job_name):
    """Copy item images to organized folder and return copied paths"""
    images = item.get('images', [])
    if not images:
        return []
    
    # Create item-specific folder
    safe_item_name = "".join(c for c in item_name if c.isalnum() or c in (' ', '-', '_')).strip()
    item_specific_folder = os.path.join(item_folder, safe_item_name)
    os.makedirs(item_specific_folder, exist_ok=True)
    
    copied_paths = []
    for i, img_path in enumerate(images):
        try:
            # Resolve the actual image path
            if os.path.isabs(img_path):
                source_path = img_path
            else:
                # Convert backslashes to forward slashes for consistency
                normalized_path = img_path.replace('\\', '/')
                if os.path.exists(normalized_path):
                    source_path = normalized_path
                else:
                    # Try with backslashes as stored
                    source_path = img_path
            
            if not os.path.exists(source_path):
                continue
                
            # Get file extension
            _, ext = os.path.splitext(source_path)
            # Create new filename
            new_filename = f"image_{i+1:03d}{ext}"
            dest_path = os.path.join(item_specific_folder, new_filename)
            
            # Copy the image
            import shutil
            shutil.copy2(source_path, dest_path)
            copied_paths.append(dest_path)
            
        except Exception:
            continue
    
    return copied_paths
    
    return copied_paths

def create_thumbnail_for_excel(img_path, max_size=(100, 75)):
    """Create a thumbnail image for Excel embedding"""
    try:
        # Normalize the path to use forward slashes
        normalized_path = img_path.replace('\\', '/')
        
        with Image.open(normalized_path) as img:
            # Convert to RGB if necessary
            if img.mode in ('RGBA', 'LA', 'P'):
                img = img.convert('RGB')
            
            # Create thumbnail
            img.thumbnail(max_size, Image.Resampling.LANCZOS)
            
            # Create temp file in same directory as source image
            img_dir = os.path.dirname(normalized_path)
            img_name = os.path.splitext(os.path.basename(normalized_path))[0]
            temp_path = os.path.join(img_dir, f"{img_name}_thumb.jpg").replace('\\', '/')
            
            img.save(temp_path, 'JPEG', quality=85)
            return temp_path
    except Exception as e:
        print(f"Error creating thumbnail for {img_path}: {e}")
        return None

def add_images_to_worksheet(ws, row, start_col, images, item_folder, item_name, job_name, max_images=5):
    """Add thumbnail images to worksheet cells and return image folder paths"""
    if not images:
        return start_col, "", []
    
    # Copy images to organized folders first
    copied_paths = copy_item_images({'images': images}, item_folder, item_name, job_name)
    image_folder_path = os.path.join(item_folder, "".join(c for c in item_name if c.isalnum() or c in (' ', '-', '_')).strip())
    
    current_col = start_col
    embedded_count = 0
    thumbnails_to_cleanup = []  # Keep track of thumbnails for later cleanup
    
    # Use the copied paths for thumbnail creation
    for i, copied_path in enumerate(copied_paths[:max_images]):  # Limit to prevent file bloat
        try:
            # Normalize path separators
            normalized_copied_path = copied_path.replace('\\', '/')
            
            if os.path.exists(normalized_copied_path) and embedded_count < max_images:
                # Create thumbnail
                thumb_path = create_thumbnail_for_excel(normalized_copied_path)
                
                if thumb_path and os.path.exists(thumb_path):
                    try:
                        # Add thumbnail to Excel
                        img_obj = OpenpyxlImage(thumb_path)
                        img_obj.width = 80
                        img_obj.height = 60
                        
                        # Position image in cell
                        cell_address = f"{get_column_letter(current_col)}{row}"
                        ws.add_image(img_obj, cell_address)
                        
                        # Set cell value to indicate image
                        ws.cell(row=row, column=current_col, value=f"Image {i+1}")
                        
                        current_col += 1
                        embedded_count += 1
                        
                        # Store thumbnail path for later cleanup
                        thumbnails_to_cleanup.append(thumb_path)
                        
                    except Exception:
                        # Clean up thumbnail on error
                        try:
                            if thumb_path and os.path.exists(thumb_path):
                                os.remove(thumb_path)
                        except:
                            pass
                        continue
        except Exception:
            continue
    
    # Set row height to accommodate images
    ws.row_dimensions[row].height = 60
    
    # Return info about image folder and thumbnails to cleanup
    folder_info = f"Images in: {os.path.basename(image_folder_path)}" if copied_paths else "No images"
    return current_col, folder_info, thumbnails_to_cleanup

def check_openpyxl():
    """Check if openpyxl is available and prompt to install if not"""
    if not OPENPYXL_AVAILABLE:
        import tkinter.messagebox as messagebox
        response = messagebox.askyesno(
            'Missing Package', 
            'The openpyxl package is required for Excel export.\n\n'
            'Would you like to install it now?\n\n'
            '(This will run: pip install openpyxl)'
        )
        if response:
            import subprocess
            import sys
            try:
                subprocess.check_call([sys.executable, "-m", "pip", "install", "openpyxl"])
                messagebox.showinfo('Success', 'openpyxl has been installed. Please restart the application.')
                return False
            except subprocess.CalledProcessError as e:
                messagebox.showerror('Error', f'Failed to install openpyxl: {e}')
                return False
        else:
            return False
    return True

def export_job_to_excel(job_data, output_path):
    """
    Export job data to Excel with multiple worksheets and organized image folders
    
    Args:
        job_data (dict): The job data to export
        output_path (str): Path where to save the Excel file
    
    Returns:
        bool: True if export was successful, False otherwise
    """
    if not check_openpyxl():
        return False
    
    try:
        # Create image folders
        output_dir = os.path.dirname(output_path)
        job_name = job_data.get('name', 'Unnamed_Job')
        base_img_folder, main_img_folder, disposal_img_folder, repair_img_folder = create_image_folders(job_name, output_dir)
        
        # Create workbook and remove default sheet
        wb = openpyxl.Workbook()
        wb.remove(wb.active)
        
        # Create worksheets
        summary_ws = wb.create_sheet("Summary")
        main_ws = wb.create_sheet("Main Inventory")
        disposal_ws = wb.create_sheet("Disposal Items")
        repair_ws = wb.create_sheet("Repair Items")
        
        # Style definitions
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        total_font = Font(bold=True)
        total_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # Create Summary worksheet
        create_summary_worksheet(summary_ws, job_data, header_font, header_fill, total_font, total_fill, border, base_img_folder, job_name)
        
        # Keep track of all thumbnails for cleanup
        all_thumbnails = []
        
        # Create Main Inventory worksheet
        main_thumbnails = create_main_inventory_worksheet(main_ws, job_data, header_font, header_fill, total_font, total_fill, border, main_img_folder, job_name)
        all_thumbnails.extend(main_thumbnails)
        
        # Create Disposal worksheet
        disposal_thumbnails = create_disposal_worksheet(disposal_ws, job_data, header_font, header_fill, total_font, total_fill, border, disposal_img_folder, job_name)
        all_thumbnails.extend(disposal_thumbnails)
        
        # Create Repair worksheet
        repair_thumbnails = create_repair_worksheet(repair_ws, job_data, header_font, header_fill, total_font, total_fill, border, repair_img_folder, job_name)
        all_thumbnails.extend(repair_thumbnails)
        
        # Save the workbook
        wb.save(output_path)
        
        # Clean up thumbnails after successful save
        for thumb_path in all_thumbnails:
            try:
                if os.path.exists(thumb_path):
                    os.remove(thumb_path)
            except:
                pass
        
        return True
        
    except Exception as e:
        import tkinter.messagebox as messagebox
        messagebox.showerror('Export Error', f'Failed to export job data: {str(e)}')
        return False

def create_summary_worksheet(ws, job_data, header_font, header_fill, total_font, total_fill, border, base_img_folder, job_name):
    """Create the summary worksheet with overall statistics"""
    
    # Job header
    ws['A1'] = f"Job Summary: {job_data.get('name', 'Unnamed Job')}"
    ws['A1'].font = Font(size=16, bold=True)
    ws['A2'] = f"Export Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    
    # Add note about image folders
    ws['A3'] = f"Images exported to: {os.path.basename(base_img_folder)}"
    ws['A3'].font = Font(italic=True)
    
    # Get all items and categorize them
    all_items = job_data.get('items', [])
    main_items = [item for item in all_items if not item.get('disposed', False) and not item.get('repaired', False)]
    disposal_items = [item for item in all_items if item.get('disposed', False)]
    repair_items = [item for item in all_items if item.get('repaired', False)]
    
    # Item counts
    ws['A4'] = "Item Counts"
    ws['A4'].font = header_font
    ws['A4'].fill = header_fill
    ws['B4'].fill = header_fill
    
    ws['A5'] = "Main Inventory Items"
    ws['B5'] = len(main_items)
    ws['A6'] = "Items for Disposal"
    ws['B6'] = len(disposal_items)
    ws['A7'] = "Items for Repair"
    ws['B7'] = len(repair_items)
    ws['A8'] = "Total Items"
    ws['B8'] = len(all_items)
    ws['A8'].font = total_font
    ws['B8'].font = total_font
    
    # Cost calculations
    pricing = job_data.get('pricing', {})
    
    ws['A10'] = "Main Inventory Costs"
    ws['A10'].font = header_font
    ws['A10'].fill = header_fill
    ws['B10'].fill = header_fill
    
    main_cleaning_cost = sum(safe_float(item.get('cleaning_cost', 0)) for item in main_items if item.get('cleaned', False))
    main_storage_cost = sum(safe_float(item.get('storage_cost', 0)) for item in main_items if item.get('stored', False))
    main_packing_cost = sum(safe_float(item.get('packing_cost', 0)) for item in main_items if item.get('packed', False))
    
    ws['A11'] = "Cleaning Costs"
    ws['B11'] = main_cleaning_cost
    ws['A12'] = "Storage Costs"
    ws['B12'] = main_storage_cost
    ws['A13'] = "Packing Costs"
    ws['B13'] = main_packing_cost
    ws['A14'] = "Main Inventory Total"
    ws['B14'] = main_cleaning_cost + main_storage_cost + main_packing_cost
    ws['A14'].font = total_font
    ws['B14'].font = total_font
    
    # Disposal costs
    ws['A16'] = "Disposal Costs"
    ws['A16'].font = header_font
    ws['A16'].fill = header_fill
    ws['B16'].fill = header_fill
    
    disposal_fees = sum(safe_float(item.get('disposal_fee', 0)) for item in disposal_items)
    replacement_fees = sum(safe_float(item.get('replacement_fee', 0)) for item in disposal_items)
    disposal_estimated_value = sum(safe_float(item.get('estimated_value', 0)) for item in disposal_items)
    
    ws['A17'] = "Disposal Fees"
    ws['B17'] = disposal_fees
    ws['A18'] = "Replacement Fees"
    ws['B18'] = replacement_fees
    ws['A19'] = "Estimated Lost Value"
    ws['B19'] = disposal_estimated_value
    ws['A20'] = "Disposal Total Cost"
    ws['B20'] = disposal_fees + replacement_fees + disposal_estimated_value
    ws['A20'].font = total_font
    ws['B20'].font = total_font
    
    # Repair costs
    ws['A22'] = "Repair Costs"
    ws['A22'].font = header_font
    ws['A22'].fill = header_fill
    ws['B22'].fill = header_fill
    
    repair_estimated = sum(safe_float(item.get('repair_value', 0)) for item in repair_items)
    repair_actual = sum(safe_float(item.get('actual_repair_cost', 0)) for item in repair_items)
    
    ws['A23'] = "Estimated Repair Costs"
    ws['B23'] = repair_estimated
    ws['A24'] = "Actual Repair Costs"
    ws['B24'] = repair_actual
    ws['A25'] = "Repair Cost Variance"
    ws['B25'] = repair_actual - repair_estimated
    ws['A25'].font = total_font
    ws['B25'].font = total_font
    
    # Grand totals
    ws['A27'] = "GRAND TOTALS"
    ws['A27'].font = Font(size=14, bold=True)
    ws['A27'].fill = total_fill
    ws['B27'].fill = total_fill
    
    grand_total_costs = (main_cleaning_cost + main_storage_cost + main_packing_cost + 
                        disposal_fees + replacement_fees + repair_actual)
    grand_total_losses = disposal_estimated_value
    
    ws['A28'] = "Total Service Costs"
    ws['B28'] = grand_total_costs
    ws['A29'] = "Total Estimated Losses"
    ws['B29'] = grand_total_losses
    ws['A30'] = "TOTAL IMPACT"
    ws['B30'] = grand_total_costs + grand_total_losses
    ws['A30'].font = Font(bold=True, size=12)
    ws['B30'].font = Font(bold=True, size=12)
    
    # Apply borders and formatting
    for row in range(4, 31):
        for col in range(1, 3):
            cell = ws.cell(row=row, column=col)
            cell.border = border
            if col == 2 and row >= 11:  # Format currency columns
                cell.number_format = '$#,##0.00'
    
    # Auto-fit columns
    ws.column_dimensions['A'].width = 25
    ws.column_dimensions['B'].width = 15

def create_main_inventory_worksheet(ws, job_data, header_font, header_fill, total_font, total_fill, border, main_img_folder, job_name):
    """Create the main inventory worksheet with embedded images"""
    
    # Keep track of thumbnails for cleanup
    all_thumbnails = []
    
    # Get main inventory items
    all_items = job_data.get('items', [])
    main_items = [item for item in all_items if not item.get('disposed', False) and not item.get('repaired', False)]
    
    # Headers - extended for images
    base_headers = ['Item Label', 'Cleaned', 'Stored', 'Packed', 'Cleaning Cost', 'Storage Cost', 'Packing Cost', 'Total Cost', 'Notes', 'Image Folder']
    # Add columns for thumbnail images
    image_headers = ['Image 1', 'Image 2', 'Image 3', 'Image 4', 'Image 5']
    headers = base_headers + image_headers
    
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.border = border
    
    # Data rows
    total_cleaning = 0
    total_storage = 0
    total_packing = 0
    
    for row, item in enumerate(main_items, 2):
        ws.cell(row=row, column=1, value=item.get('label', 'Unnamed'))
        ws.cell(row=row, column=2, value='Yes' if item.get('cleaned', False) else 'No')
        ws.cell(row=row, column=3, value='Yes' if item.get('stored', False) else 'No')
        ws.cell(row=row, column=4, value='Yes' if item.get('packed', False) else 'No')
        
        cleaning_cost = safe_float(item.get('cleaning_cost', 0)) if item.get('cleaned', False) else 0
        storage_cost = safe_float(item.get('storage_cost', 0)) if item.get('stored', False) else 0
        packing_cost = safe_float(item.get('packing_cost', 0)) if item.get('packed', False) else 0
        item_total = cleaning_cost + storage_cost + packing_cost
        
        ws.cell(row=row, column=5, value=cleaning_cost)
        ws.cell(row=row, column=6, value=storage_cost)
        ws.cell(row=row, column=7, value=packing_cost)
        ws.cell(row=row, column=8, value=item_total)
        ws.cell(row=row, column=9, value=item.get('notes', ''))
        
        # Handle images
        images = item.get('images', [])
        if images:
            # Add images and get folder info
            end_col, folder_info, thumbnails = add_images_to_worksheet(
                ws, row, 11, images, main_img_folder, item.get('label', 'Unnamed'), job_name
            )
            ws.cell(row=row, column=10, value=folder_info)
            all_thumbnails.extend(thumbnails)
        else:
            ws.cell(row=row, column=10, value="No images")
        
        total_cleaning += cleaning_cost
        total_storage += storage_cost
        total_packing += packing_cost
        
        # Apply borders to base columns
        for col in range(1, 11):
            ws.cell(row=row, column=col).border = border
            if col in [5, 6, 7, 8]:  # Currency columns
                ws.cell(row=row, column=col).number_format = '$#,##0.00'
    
    # Totals row
    totals_row = len(main_items) + 2
    ws.cell(row=totals_row, column=1, value="TOTALS").font = total_font
    ws.cell(row=totals_row, column=5, value=total_cleaning).font = total_font
    ws.cell(row=totals_row, column=6, value=total_storage).font = total_font
    ws.cell(row=totals_row, column=7, value=total_packing).font = total_font
    ws.cell(row=totals_row, column=8, value=total_cleaning + total_storage + total_packing).font = total_font
    
    for col in range(1, 11):
        cell = ws.cell(row=totals_row, column=col)
        cell.fill = total_fill
        cell.border = border
        if col in [5, 6, 7, 8]:
            cell.number_format = '$#,##0.00'
    
    # Auto-fit columns
    for col in range(1, 11):
        if col in [11, 12, 13, 14, 15]:  # Image columns
            ws.column_dimensions[get_column_letter(col)].width = 12
        else:
            ws.column_dimensions[get_column_letter(col)].width = 15
    
    return all_thumbnails

def create_disposal_worksheet(ws, job_data, header_font, header_fill, total_font, total_fill, border, disposal_img_folder, job_name):
    """Create the disposal items worksheet with embedded images"""
    
    # Keep track of thumbnails for cleanup
    all_thumbnails = []
    
    # Get disposal items
    all_items = job_data.get('items', [])
    disposal_items = [item for item in all_items if item.get('disposed', False)]
    
    # Headers - extended for images
    base_headers = ['Item Label', 'Disposal Type', 'Disposal Fee', 'Replacement Fee', 'Estimated Value', 'Total Cost', 'Replacement Links', 'Notes', 'Image Folder']
    image_headers = ['Image 1', 'Image 2', 'Image 3', 'Image 4', 'Image 5']
    headers = base_headers + image_headers
    
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.border = border
    
    # Data rows
    total_disposal = 0
    total_replacement = 0
    total_estimated = 0
    
    for row, item in enumerate(disposal_items, 2):
        ws.cell(row=row, column=1, value=item.get('label', 'Unnamed'))
        disposal_type = item.get('disposal_type', 'dispose_only').replace('_', ' ').title()
        ws.cell(row=row, column=2, value=disposal_type)
        
        disposal_fee = safe_float(item.get('disposal_fee', 0))
        replacement_fee = safe_float(item.get('replacement_fee', 0))
        estimated_value = safe_float(item.get('estimated_value', 0))
        item_total = disposal_fee + replacement_fee + estimated_value
        
        ws.cell(row=row, column=3, value=disposal_fee)
        ws.cell(row=row, column=4, value=replacement_fee)
        ws.cell(row=row, column=5, value=estimated_value)
        ws.cell(row=row, column=6, value=item_total)
        ws.cell(row=row, column=7, value=item.get('replacement_links', ''))
        ws.cell(row=row, column=8, value=item.get('notes', ''))
        
        # Handle images
        images = item.get('images', [])
        if images:
            end_col, folder_info, thumbnails = add_images_to_worksheet(
                ws, row, 10, images, disposal_img_folder, item.get('label', 'Unnamed'), job_name
            )
            ws.cell(row=row, column=9, value=folder_info)
            all_thumbnails.extend(thumbnails)
        else:
            ws.cell(row=row, column=9, value="No images")
        
        total_disposal += disposal_fee
        total_replacement += replacement_fee
        total_estimated += estimated_value
        
        # Apply borders to base columns
        for col in range(1, 10):
            ws.cell(row=row, column=col).border = border
            if col in [3, 4, 5, 6]:  # Currency columns
                ws.cell(row=row, column=col).number_format = '$#,##0.00'
    
    # Totals row
    totals_row = len(disposal_items) + 2
    ws.cell(row=totals_row, column=1, value="TOTALS").font = total_font
    ws.cell(row=totals_row, column=3, value=total_disposal).font = total_font
    ws.cell(row=totals_row, column=4, value=total_replacement).font = total_font
    ws.cell(row=totals_row, column=5, value=total_estimated).font = total_font
    ws.cell(row=totals_row, column=6, value=total_disposal + total_replacement + total_estimated).font = total_font
    
    for col in range(1, 10):
        cell = ws.cell(row=totals_row, column=col)
        cell.fill = total_fill
        cell.border = border
        if col in [3, 4, 5, 6]:
            cell.number_format = '$#,##0.00'
    
    # Auto-fit columns
    for col in range(1, 15):
        if col in [10, 11, 12, 13, 14]:  # Image columns
            ws.column_dimensions[get_column_letter(col)].width = 12
        else:
            ws.column_dimensions[get_column_letter(col)].width = 15
    
    return all_thumbnails

def create_repair_worksheet(ws, job_data, header_font, header_fill, total_font, total_fill, border, repair_img_folder, job_name):
    """Create the repair items worksheet with embedded images"""
    
    # Keep track of thumbnails for cleanup
    all_thumbnails = []
    
    # Get repair items
    all_items = job_data.get('items', [])
    repair_items = [item for item in all_items if item.get('repaired', False)]
    
    # Headers - extended for images
    base_headers = ['Item Label', 'Estimated Cost', 'Actual Cost', 'Variance', 'Invoice', 'Replacement Parts', 'Notes', 'Image Folder']
    image_headers = ['Image 1', 'Image 2', 'Image 3', 'Image 4', 'Image 5']
    headers = base_headers + image_headers
    
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.border = border
    
    # Data rows
    total_estimated = 0
    total_actual = 0
    
    for row, item in enumerate(repair_items, 2):
        ws.cell(row=row, column=1, value=item.get('label', 'Unnamed'))
        
        estimated_cost = safe_float(item.get('repair_value', 0))
        actual_cost = safe_float(item.get('actual_repair_cost', 0))
        variance = actual_cost - estimated_cost
        
        ws.cell(row=row, column=2, value=estimated_cost)
        ws.cell(row=row, column=3, value=actual_cost)
        ws.cell(row=row, column=4, value=variance)
        ws.cell(row=row, column=5, value=item.get('repair_invoice', ''))
        ws.cell(row=row, column=6, value=item.get('replacement_parts', ''))
        ws.cell(row=row, column=7, value=item.get('notes', ''))
        
        # Handle images
        images = item.get('images', [])
        if images:
            end_col, folder_info, thumbnails = add_images_to_worksheet(
                ws, row, 9, images, repair_img_folder, item.get('label', 'Unnamed'), job_name
            )
            ws.cell(row=row, column=8, value=folder_info)
            all_thumbnails.extend(thumbnails)
        else:
            ws.cell(row=row, column=8, value="No images")
        
        total_estimated += estimated_cost
        total_actual += actual_cost
        
        # Apply borders and highlight negative variances
        for col in range(1, 9):
            cell = ws.cell(row=row, column=col)
            cell.border = border
            if col in [2, 3, 4]:  # Currency columns
                cell.number_format = '$#,##0.00'
                if col == 4 and variance < 0:  # Negative variance
                    cell.fill = PatternFill(start_color="FFE6E6", end_color="FFE6E6", fill_type="solid")
    
    # Totals row
    totals_row = len(repair_items) + 2
    total_variance = total_actual - total_estimated
    
    ws.cell(row=totals_row, column=1, value="TOTALS").font = total_font
    ws.cell(row=totals_row, column=2, value=total_estimated).font = total_font
    ws.cell(row=totals_row, column=3, value=total_actual).font = total_font
    ws.cell(row=totals_row, column=4, value=total_variance).font = total_font
    
    for col in range(1, 9):
        cell = ws.cell(row=totals_row, column=col)
        cell.fill = total_fill
        cell.border = border
        if col in [2, 3, 4]:
            cell.number_format = '$#,##0.00'
    
    # Auto-fit columns
    for col in range(1, 14):
        if col in [9, 10, 11, 12, 13]:  # Image columns
            ws.column_dimensions[get_column_letter(col)].width = 12
        else:
            ws.column_dimensions[get_column_letter(col)].width = 15
    
    return all_thumbnails

def get_job_export_filename(job_name):
    """Generate a filename for the job export"""
    safe_name = "".join(c for c in job_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    return f"{safe_name}_Export_{timestamp}.xlsx"
