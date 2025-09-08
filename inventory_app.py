import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import cv2
import threading
from datetime import datetime
import export_job


# Constants
JOBS_DIR = 'jobs'
IMAGES_DIR = 'images'
EXPORT_DIR = 'exports'

# Ensure directories exist

def ensure_dirs():
    os.makedirs(JOBS_DIR, exist_ok=True)
    os.makedirs(IMAGES_DIR, exist_ok=True)
    os.makedirs(EXPORT_DIR, exist_ok=True)


# Job file helpers
def job_file_path(job_name):
    safe_name = job_name.replace(' ', '_')
    return os.path.join(JOBS_DIR, f'{safe_name}.json')

def job_images_dir(job_name):
    safe_name = job_name.replace(' ', '_')
    return os.path.join(IMAGES_DIR, safe_name)

def list_jobs():
    jobs = []
    if not os.path.exists(JOBS_DIR):
        return jobs
    for fname in os.listdir(JOBS_DIR):
        if fname.endswith('.json'):
            try:
                with open(os.path.join(JOBS_DIR, fname), 'r', encoding='utf-8') as f:
                    job = json.load(f)
                    jobs.append(job)
            except Exception:
                continue
    return jobs

def save_job(job):
    path = job_file_path(job['name'])
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(job, f, indent=2)

# Main Application Class
class InventoryApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Moving Company Inventory')
        self.geometry('600x400')
        self.minsize(600, 400)  # Set minimum size but allow expansion
        self.resizable(True, True)  # Make window resizable
        ensure_dirs()
        self.jobs = list_jobs()
        self.create_main_screen()

    def create_main_screen(self):
        for widget in self.winfo_children():
            widget.destroy()
        ttk.Label(self, text='Select a Job', font=('Arial', 16)).pack(pady=10)
        self.jobs_listbox = tk.Listbox(self, width=50)
        self.jobs_listbox.pack(pady=10)
        self.jobs = list_jobs()
        for job in self.jobs:
            self.jobs_listbox.insert(tk.END, job['name'])
        btn_frame = ttk.Frame(self)
        btn_frame.pack(pady=10)
        ttk.Button(btn_frame, text='Open Job', command=self.open_job).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text='New Job', command=self.new_job).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text='Export Job', command=self.export_job).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text='Import Job', command=self.import_job).pack(side=tk.LEFT, padx=5)

    def open_job(self):
        idx = self.jobs_listbox.curselection()
        if not idx:
            messagebox.showinfo('Info', 'Please select a job.')
            return
        self.current_job = self.jobs[idx[0]]
        self.show_job_screen()

    def show_job_screen(self):
        for widget in self.winfo_children():
            widget.destroy()
        job = self.current_job
        ttk.Label(self, text=f"Job: {job['name']}", font=('Arial', 16)).pack(pady=10)
        
        # Create notebook for tabs
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Main inventory tab
        main_frame = ttk.Frame(notebook)
        notebook.add(main_frame, text='Main Inventory')
        
        # Item list
        self.items_listbox = tk.Listbox(main_frame, width=60)
        self.items_listbox.pack(pady=10, expand=True, fill=tk.BOTH)
        # Only show items that are NOT disposed or repaired
        items = sorted([item for item in job['items'] if not item.get('disposed', False) and not item.get('repaired', False)], key=lambda x: x.get('label', ''))
        for item in items:
            self.items_listbox.insert(tk.END, item.get('label', 'Unnamed Item'))
        
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(pady=10)
        ttk.Button(btn_frame, text='Add Item', command=self.add_item).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text='Edit Item', command=self.edit_item).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text='Delete Item', command=lambda: self.delete_item_from_main()).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text='Settings', command=self.pricing_settings).pack(side=tk.LEFT, padx=5)
        
        # Disposal tab
        disposal_frame = ttk.Frame(notebook)
        notebook.add(disposal_frame, text='Disposal List')
        
        self.disposal_listbox = tk.Listbox(disposal_frame, width=60)
        self.disposal_listbox.pack(pady=10, expand=True, fill=tk.BOTH)
        disposal_items = [item for item in job['items'] if item.get('disposed', False)]
        for item in disposal_items:
            disposal_fee = item.get('disposal_fee', 0)
            replacement_fee = item.get('replacement_fee', 0)
            total_cost = disposal_fee + replacement_fee
            disposal_type = item.get('disposal_type', 'dispose_only').replace('_', ' ').title()
            cost_str = f" ({disposal_type} - Total: ${total_cost})"
            self.disposal_listbox.insert(tk.END, item.get('label', 'Unnamed Item') + cost_str)
        
        disposal_btn_frame = ttk.Frame(disposal_frame)
        disposal_btn_frame.pack(pady=10)
        ttk.Button(disposal_btn_frame, text='Add Item', command=self.add_item).pack(side=tk.LEFT, padx=5)
        ttk.Button(disposal_btn_frame, text='Edit Item', command=lambda: self.edit_disposal_item()).pack(side=tk.LEFT, padx=5)
        ttk.Button(disposal_btn_frame, text='Delete Item', command=lambda: self.delete_item_from_disposal()).pack(side=tk.LEFT, padx=5)
        ttk.Button(disposal_btn_frame, text='Settings', command=self.pricing_settings).pack(side=tk.LEFT, padx=5)
        
        # Repair tab
        repair_frame = ttk.Frame(notebook)
        notebook.add(repair_frame, text='Repair List')
        
        self.repair_listbox = tk.Listbox(repair_frame, width=60)
        self.repair_listbox.pack(pady=10, expand=True, fill=tk.BOTH)
        repair_items = [item for item in job['items'] if item.get('repaired', False)]
        for item in repair_items:
            value_str = f" (Est. Repair: ${item.get('repair_value', 'N/A')})" if item.get('repair_value') else " (No repair cost set)"
            self.repair_listbox.insert(tk.END, item.get('label', 'Unnamed Item') + value_str)
        
        repair_btn_frame = ttk.Frame(repair_frame)
        repair_btn_frame.pack(pady=10)
        ttk.Button(repair_btn_frame, text='Add Item', command=self.add_item).pack(side=tk.LEFT, padx=5)
        ttk.Button(repair_btn_frame, text='Edit Item', command=lambda: self.edit_repair_item()).pack(side=tk.LEFT, padx=5)
        ttk.Button(repair_btn_frame, text='Delete Item', command=lambda: self.delete_item_from_repair()).pack(side=tk.LEFT, padx=5)
        ttk.Button(repair_btn_frame, text='Settings', command=self.pricing_settings).pack(side=tk.LEFT, padx=5)
        
        # Back button at bottom
        ttk.Button(self, text='Back to Jobs', command=self.create_main_screen).pack(pady=10)

    def add_item(self):
        self.item_editor()

    def edit_disposal_item(self):
        idx = self.disposal_listbox.curselection()
        if not idx:
            messagebox.showinfo('Info', 'Select an item to edit.')
            return
        job = self.current_job
        disposal_items = [item for item in job['items'] if item.get('disposed', False)]
        item = disposal_items[idx[0]]
        # Find original index in job items
        edit_idx = job['items'].index(item)
        self.disposal_item_editor(item, edit_idx)
    
    def edit_repair_item(self):
        idx = self.repair_listbox.curselection()
        if not idx:
            messagebox.showinfo('Info', 'Select an item to edit.')
            return
        job = self.current_job
        repair_items = [item for item in job['items'] if item.get('repaired', False)]
        item = repair_items[idx[0]]
        # Find original index in job items
        edit_idx = job['items'].index(item)
        self.repair_item_editor(item, edit_idx)

    def pricing_settings(self):
        top = tk.Toplevel(self)
        top.title('Settings')
        top.geometry('400x400')
        top.minsize(400, 400)  # Set minimum size but allow expansion
        top.resizable(True, True)  # Make window resizable
        job = self.current_job
        pricing = job.get('pricing', {})
        
        # Create notebook for tabs
        notebook = ttk.Notebook(top)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Pricing tab
        pricing_frame = ttk.Frame(notebook)
        notebook.add(pricing_frame, text='Pricing')
        
        ttk.Label(pricing_frame, text='Default Costs:').pack(pady=10)
        
        vars_dict = {}
        costs = ['cleaning', 'storage', 'disposal', 'packing']
        for cost in costs:
            frame = ttk.Frame(pricing_frame)
            frame.pack(pady=5)
            ttk.Label(frame, text=f'{cost.capitalize()}:').pack(side=tk.LEFT)
            var = tk.StringVar(value=str(pricing.get(cost, 0.0)))
            vars_dict[cost] = var
            ttk.Entry(frame, textvariable=var, width=10).pack(side=tk.LEFT, padx=5)
            ttk.Label(frame, text='$').pack(side=tk.LEFT)
        
        # Camera tab
        camera_frame = ttk.Frame(notebook)
        notebook.add(camera_frame, text='Camera')
        
        ttk.Label(camera_frame, text='Camera Settings:').pack(pady=10)
        
        # Get available cameras
        available_cameras = self.get_available_cameras()
        
        camera_var = tk.StringVar()
        current_camera = job.get('camera_settings', {}).get('selected_device', 0)
        # Set the initial value to match the format in available_cameras
        if current_camera >= 0 and f"Camera {current_camera}" in available_cameras:
            camera_var.set(f"Camera {current_camera}")
        elif available_cameras:
            camera_var.set(available_cameras[0])
        
        ttk.Label(camera_frame, text='Select Camera Device:').pack(pady=5)
        camera_combo = ttk.Combobox(camera_frame, textvariable=camera_var, values=available_cameras, state='readonly')
        camera_combo.pack(pady=5)
        
        # Test camera button
        def test_camera():
            try:
                # Extract camera index from "Camera X" format
                camera_text = camera_var.get()
                if camera_text.startswith("Camera "):
                    camera_index = int(camera_text.split(" ")[1])
                else:
                    camera_index = 0
                self.test_camera_preview(camera_index)
            except ValueError:
                messagebox.showerror('Error', 'Invalid camera selection')
        
        ttk.Button(camera_frame, text='Test Camera', command=test_camera).pack(pady=10)
        
        def save_settings():
            # Save pricing settings
            new_pricing = {}
            for cost, var in vars_dict.items():
                try:
                    new_pricing[cost] = float(var.get())
                except ValueError:
                    new_pricing[cost] = 0.0
            job['pricing'] = new_pricing
            
            # Save camera settings
            if 'camera_settings' not in job:
                job['camera_settings'] = {}
            try:
                # Extract camera index from "Camera X" format
                camera_text = camera_var.get()
                if camera_text.startswith("Camera "):
                    camera_index = int(camera_text.split(" ")[1])
                else:
                    camera_index = 0
                job['camera_settings']['selected_device'] = camera_index
            except (ValueError, IndexError):
                job['camera_settings']['selected_device'] = 0
            
            save_job(job)
            top.destroy()
        
        ttk.Button(top, text='Save', command=save_settings).pack(pady=10)
        ttk.Button(top, text='Cancel', command=top.destroy).pack()

    def preview_image(self, img_path, parent_window):
        try:
            from PIL import Image, ImageTk
            img = Image.open(img_path)
            win = tk.Toplevel(parent_window)
            win.title('Image Preview')
            img.thumbnail((600, 600))
            img_tk = ImageTk.PhotoImage(img)
            lbl = tk.Label(win, image=img_tk)
            lbl.image = img_tk
            lbl.pack()
        except Exception as e:
            messagebox.showerror('Error', f'Cannot open image: {e}')
        
    def edit_item(self):
        idx = self.items_listbox.curselection()
        if not idx:
            messagebox.showinfo('Info', 'Select an item to edit.')
            return
        job = self.current_job
        # Only get items that are NOT disposed or repaired
        items = sorted([item for item in job['items'] if not item.get('disposed', False) and not item.get('repaired', False)], key=lambda x: x.get('label', ''))
        item = items[idx[0]]
        self.item_editor(item, edit_idx=job['items'].index(item))

    def show_disposal_popup(self, existing_item=None, edit_idx=None, source_popup=None):
        """Show disposal information collection popup - can be used from main editor or move functions"""
        # Ask disposal type first
        disposal_popup = tk.Toplevel(self)
        disposal_popup.title('Disposal Options')
        disposal_popup.geometry('350x200')
        disposal_popup.minsize(350, 200)  # Set minimum size but allow expansion
        disposal_popup.resizable(True, True)  # Make window resizable
        disposal_popup.grab_set()  # Make it modal
        
        ttk.Label(disposal_popup, text='How do you want to handle this item?', font=('Arial', 10, 'bold')).pack(pady=10)
        
        def collect_disposal_info(disposal_type):
            disposal_popup.destroy()
            
            # Create disposal info collection popup
            info_popup = tk.Toplevel(self)
            info_popup.title('Disposal Information')
            info_popup.geometry('450x500')  # Made taller
            info_popup.minsize(450, 500)  # Set minimum size but allow expansion
            info_popup.resizable(True, True)  # Make window resizable
            info_popup.grab_set()  # Make it modal
            
            ttk.Label(info_popup, text=f'Disposal Type: {disposal_type.replace("_", " ").title()}', 
                     font=('Arial', 10, 'bold')).pack(pady=10)
            
            # Disposal fee
            disposal_frame = ttk.LabelFrame(info_popup, text='Disposal Costs')
            disposal_frame.pack(fill=tk.X, padx=20, pady=10)
            
            ttk.Label(disposal_frame, text='Disposal Fee: $').pack(pady=5)
            disposal_fee_var = tk.StringVar()
            disposal_entry = ttk.Entry(disposal_frame, textvariable=disposal_fee_var, width=15)
            disposal_entry.pack(pady=5)
            disposal_entry.focus()
            
            # Replacement cost (only if dispose and replace)
            replacement_fee_var = tk.StringVar()
            if disposal_type == 'dispose_and_replace':
                ttk.Label(disposal_frame, text='Replacement Cost: $').pack(pady=(10,5))
                replacement_entry = ttk.Entry(disposal_frame, textvariable=replacement_fee_var, width=15)
                replacement_entry.pack(pady=5)
            
            # Optional fields
            optional_frame = ttk.LabelFrame(info_popup, text='Optional Information')
            optional_frame.pack(fill=tk.X, padx=20, pady=10)
            
            ttk.Label(optional_frame, text='Estimated Item Value: $').pack(pady=5)
            value_var = tk.StringVar()
            ttk.Entry(optional_frame, textvariable=value_var, width=15).pack(pady=5)
            
            if disposal_type == 'dispose_and_replace':
                ttk.Label(optional_frame, text='Replacement Item Links:').pack(pady=(10,5))
                links_text = tk.Text(optional_frame, width=40, height=4)
                links_text.pack(pady=5)
            else:
                links_text = None
            
            # Save/Cancel buttons
            button_frame = ttk.Frame(info_popup)
            button_frame.pack(pady=20)
            
            def save_disposal_info():
                # Validate and save
                try:
                    disposal_fee = float(disposal_fee_var.get()) if disposal_fee_var.get().strip() else 0.0
                except ValueError:
                    disposal_fee = 0.0
                
                try:
                    replacement_fee = float(replacement_fee_var.get()) if replacement_fee_var.get().strip() else 0.0
                except ValueError:
                    replacement_fee = 0.0
                
                try:
                    estimated_value = float(value_var.get()) if value_var.get().strip() else 0.0
                except ValueError:
                    estimated_value = 0.0
                
                # Create new item with disposal info
                if existing_item:
                    # Moving from another list - preserve existing data
                    new_item = existing_item.copy()
                    new_item['disposed'] = True
                    new_item['repaired'] = False  # Remove from repair list if moving
                    # Clear repair-specific values if moving from repair
                    if existing_item.get('repaired', False):
                        new_item['repair_value'] = 0.0
                        new_item['actual_repair_cost'] = 0.0
                        new_item['repair_invoice'] = ''
                        new_item['replacement_parts'] = ''
                else:
                    # New item from main editor - clear main list values when moving to disposal
                    new_item = {
                        'label': self._temp_item_data['label'],
                        'notes': self._temp_item_data['notes'],
                        'images': self._temp_item_data['images'],
                        'disposed': True,
                        # Clear main list service values
                        'cleaned': False,
                        'packed': False,
                        'stored': False,
                        'cleaning_cost': 0.0,
                        'packing_cost': 0.0,
                        'storage_cost': 0.0,
                    }
                
                # Add disposal-specific fields
                new_item['disposal_type'] = disposal_type
                new_item['disposal_fee'] = disposal_fee
                new_item['replacement_fee'] = replacement_fee
                new_item['estimated_value'] = estimated_value
                
                if links_text:
                    new_item['replacement_links'] = links_text.get('1.0', 'end').strip()
                
                job = self.current_job
                if edit_idx is not None:
                    job['items'][edit_idx] = new_item
                else:
                    job['items'].append(new_item)
                
                save_job(job)
                info_popup.destroy()
                if source_popup:
                    source_popup.destroy()
                self.show_job_screen()
            
            def skip_disposal_info():
                # Save with minimal info
                if existing_item:
                    existing_item['disposed'] = True
                    existing_item['repaired'] = False
                    existing_item['disposal_type'] = disposal_type
                    existing_item['disposal_fee'] = 0.0
                    existing_item['replacement_fee'] = 0.0
                    # Clear repair-specific values if moving from repair
                    if existing_item.get('repaired', False):
                        existing_item['repair_value'] = 0.0
                        existing_item['actual_repair_cost'] = 0.0
                        existing_item['repair_invoice'] = ''
                        existing_item['replacement_parts'] = ''
                    save_job(self.current_job)
                else:
                    # Moving from main editor - use temp data but clear main list values
                    new_item = {
                        'label': self._temp_item_data['label'],
                        'notes': self._temp_item_data['notes'],
                        'images': self._temp_item_data['images'],
                        'disposed': True,
                        'disposal_type': disposal_type,
                        'disposal_fee': 0.0,
                        'replacement_fee': 0.0,
                        'estimated_value': 0.0,
                        'replacement_links': '',
                        # Clear main list service values
                        'cleaned': False,
                        'packed': False,
                        'stored': False,
                        'cleaning_cost': 0.0,
                        'packing_cost': 0.0,
                        'storage_cost': 0.0,
                    }
                    
                    job = self.current_job
                    if edit_idx is not None:
                        job['items'][edit_idx] = new_item
                    else:
                        job['items'].append(new_item)
                    
                    save_job(job)
                
                info_popup.destroy()
                if source_popup:
                    source_popup.destroy()
                self.show_job_screen()
            
            ttk.Button(button_frame, text='Save', command=save_disposal_info).pack(side=tk.LEFT, padx=10)
            ttk.Button(button_frame, text='Skip', command=skip_disposal_info).pack(side=tk.LEFT, padx=10)
            ttk.Button(button_frame, text='Cancel', command=info_popup.destroy).pack(side=tk.LEFT, padx=10)
        
        btn_frame = ttk.Frame(disposal_popup)
        btn_frame.pack(pady=10)
        ttk.Button(btn_frame, text='Dispose Only', 
                  command=lambda: collect_disposal_info('dispose_only')).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text='Dispose & Replace', 
                  command=lambda: collect_disposal_info('dispose_and_replace')).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text='Cancel', command=disposal_popup.destroy).pack(side=tk.LEFT, padx=5)

    def show_repair_popup(self, existing_item=None, edit_idx=None, source_popup=None):
        """Show repair information collection popup - can be used from main editor or move functions"""
        # Create repair info collection popup
        repair_popup = tk.Toplevel(self)
        repair_popup.title('Repair Information')
        repair_popup.geometry('500x650')  # Made taller
        repair_popup.minsize(500, 650)  # Set minimum size but allow expansion
        repair_popup.resizable(True, True)  # Make window resizable
        repair_popup.grab_set()  # Make it modal
        
        ttk.Label(repair_popup, text='Repair Item Information', font=('Arial', 12, 'bold')).pack(pady=10)
        
        # Repair costs
        cost_frame = ttk.LabelFrame(repair_popup, text='Repair Costs')
        cost_frame.pack(fill=tk.X, padx=20, pady=10)
        
        ttk.Label(cost_frame, text='Estimated Repair Cost: $').pack(pady=5)
        repair_value_var = tk.StringVar()
        repair_value_entry = ttk.Entry(cost_frame, textvariable=repair_value_var, width=15)
        repair_value_entry.pack(pady=5)
        repair_value_entry.focus()
        
        ttk.Label(cost_frame, text='Actual Repair Cost: $').pack(pady=(10,5))
        actual_repair_var = tk.StringVar()
        ttk.Entry(cost_frame, textvariable=actual_repair_var, width=15).pack(pady=5)
        
        # Repair invoice
        invoice_frame = ttk.LabelFrame(repair_popup, text='Documentation')
        invoice_frame.pack(fill=tk.X, padx=20, pady=10)
        
        ttk.Label(invoice_frame, text='Repair Invoice (file path):').pack(pady=(5,0))
        invoice_var = tk.StringVar()
        invoice_entry_frame = ttk.Frame(invoice_frame)
        invoice_entry_frame.pack(pady=5)
        ttk.Entry(invoice_entry_frame, textvariable=invoice_var, width=30).pack(side=tk.LEFT)
        
        def browse_invoice():
            file_path = filedialog.askopenfilename(filetypes=[('PDF Files', '*.pdf'), ('All Files', '*.*')])
            if file_path:
                invoice_var.set(file_path)
        ttk.Button(invoice_entry_frame, text='Browse', command=browse_invoice).pack(side=tk.LEFT, padx=5)
        
        # Replacement parts
        parts_frame = ttk.LabelFrame(repair_popup, text='Parts & Notes')
        parts_frame.pack(fill=tk.X, padx=20, pady=10)
        
        ttk.Label(parts_frame, text='Replacement Parts Links:').pack(pady=(5,0))
        parts_text = tk.Text(parts_frame, width=40, height=6)
        parts_text.pack(pady=5)
        
        # Save/Cancel buttons
        button_frame = ttk.Frame(repair_popup)
        button_frame.pack(pady=20)
        
        def save_repair_info():
            # Validate and save
            try:
                repair_value = float(repair_value_var.get()) if repair_value_var.get().strip() else None
            except ValueError:
                repair_value = None
            
            try:
                actual_repair_cost = float(actual_repair_var.get()) if actual_repair_var.get().strip() else None
            except ValueError:
                actual_repair_cost = None
            
            # Create new item with repair info
            if existing_item:
                # Moving from another list - preserve existing data
                new_item = existing_item.copy()
                new_item['repaired'] = True
                new_item['disposed'] = False  # Remove from disposal list if moving
                # Clear disposal-specific values if moving from disposal
                if existing_item.get('disposed', False):
                    new_item['disposal_type'] = ''
                    new_item['disposal_fee'] = 0.0
                    new_item['replacement_fee'] = 0.0
                    new_item['estimated_value'] = 0.0
                    new_item['replacement_links'] = ''
            else:
                # New item from main editor - clear main list values when moving to repair
                new_item = {
                    'label': self._temp_item_data['label'],
                    'notes': self._temp_item_data['notes'],
                    'images': self._temp_item_data['images'],
                    'repaired': True,
                    # Clear main list service values
                    'cleaned': False,
                    'packed': False,
                    'stored': False,
                    'cleaning_cost': 0.0,
                    'packing_cost': 0.0,
                    'storage_cost': 0.0,
                }
            
            # Add repair-specific fields
            new_item['repair_value'] = repair_value
            new_item['actual_repair_cost'] = actual_repair_cost
            new_item['repair_invoice'] = invoice_var.get().strip()
            new_item['replacement_parts'] = parts_text.get('1.0', 'end').strip()
            
            job = self.current_job
            if edit_idx is not None:
                job['items'][edit_idx] = new_item
            else:
                job['items'].append(new_item)
            
            save_job(job)
            repair_popup.destroy()
            if source_popup:
                source_popup.destroy()
            self.show_job_screen()
        
        def skip_repair_info():
            # Save with minimal info
            if existing_item:
                existing_item['repaired'] = True
                existing_item['disposed'] = False
                # Clear disposal-specific values if moving from disposal
                if existing_item.get('disposed', False):
                    existing_item['disposal_type'] = ''
                    existing_item['disposal_fee'] = 0.0
                    existing_item['replacement_fee'] = 0.0
                    existing_item['estimated_value'] = 0.0
                    existing_item['replacement_links'] = ''
                save_job(self.current_job)
            else:
                # Moving from main editor - use temp data but clear main list values
                new_item = {
                    'label': self._temp_item_data['label'],
                    'notes': self._temp_item_data['notes'],
                    'images': self._temp_item_data['images'],
                    'repaired': True,
                    'repair_value': None,
                    'actual_repair_cost': None,
                    'repair_invoice': '',
                    'replacement_parts': '',
                    # Clear main list service values
                    'cleaned': False,
                    'packed': False,
                    'stored': False,
                    'cleaning_cost': 0.0,
                    'packing_cost': 0.0,
                    'storage_cost': 0.0,
                }
                
                job = self.current_job
                if edit_idx is not None:
                    job['items'][edit_idx] = new_item
                else:
                    job['items'].append(new_item)
                
                save_job(job)
            
            repair_popup.destroy()
            if source_popup:
                source_popup.destroy()
            self.show_job_screen()
        
        ttk.Button(button_frame, text='Save', command=save_repair_info).pack(side=tk.LEFT, padx=10)
        ttk.Button(button_frame, text='Skip', command=skip_repair_info).pack(side=tk.LEFT, padx=10)
        ttk.Button(button_frame, text='Cancel', command=repair_popup.destroy).pack(side=tk.LEFT, padx=10)

    def disposal_item_editor(self, item, edit_idx):
        import shutil
        top = tk.Toplevel(self)
        top.title('Edit Disposal Item')
        top.geometry('600x700')
        top.minsize(600, 700)  # Set minimum size but allow expansion
        top.resizable(True, True)  # Make window resizable
        
        ttk.Label(top, text=f"Item: {item.get('label', 'Unnamed')}", font=('Arial', 12)).pack(pady=10)
        
        # Notes section
        notes_frame = ttk.LabelFrame(top, text='Notes/Description')
        notes_frame.pack(fill=tk.X, padx=10, pady=5)
        notes_text = tk.Text(notes_frame, width=60, height=4)
        notes_text.insert('1.0', item.get('notes', ''))
        notes_text.pack(padx=5, pady=5)
        
        # Images section with full functionality
        from PIL import Image, ImageTk
        images = list(item.get('images', []))
        images_frame = ttk.LabelFrame(top, text='Images')
        images_frame.pack(fill=tk.X, padx=10, pady=5)
        # Store references to thumbnails to prevent garbage collection
        image_thumbs = []
        thumb_size = (64, 64)

        thumbs_canvas = tk.Canvas(images_frame, width=350, height=80, bg='white', scrollregion=(0,0,1000,80))
        thumbs_canvas.pack(side=tk.LEFT, padx=5, pady=5, fill=tk.X, expand=True)
        thumbs_scroll = ttk.Scrollbar(images_frame, orient='horizontal', command=thumbs_canvas.xview)
        thumbs_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        thumbs_canvas.configure(xscrollcommand=thumbs_scroll.set)

        def show_thumbnails():
            thumbs_canvas.delete('all')
            image_thumbs.clear()
            for idx, img_path in enumerate(images):
                try:
                    img = Image.open(img_path)
                    img.thumbnail(thumb_size)
                    thumb = ImageTk.PhotoImage(img)
                    image_thumbs.append(thumb)
                    x = 10 + idx * (thumb_size[0] + 10)
                    img_id = thumbs_canvas.create_image(x, 10, anchor='nw', image=thumb)
                    # Add click event
                    def make_callback(path=img_path):
                        return lambda e: self.preview_image(path, top)
                    thumbs_canvas.tag_bind(img_id, '<Button-1>', make_callback())
                except Exception:
                    continue

        def add_image_file():
            file_path = filedialog.askopenfilename(filetypes=[('Image Files', '*.png;*.jpg;*.jpeg;*.bmp;*.gif')])
            if not file_path:
                return
            job_img_dir = job_images_dir(self.current_job['name'])
            os.makedirs(job_img_dir, exist_ok=True)
            dest_name = os.path.basename(file_path)
            dest_path = os.path.join(job_img_dir, dest_name)
            # Avoid overwrite
            base, ext = os.path.splitext(dest_name)
            count = 1
            while os.path.exists(dest_path):
                dest_name = f"{base}_{count}{ext}"
                dest_path = os.path.join(job_img_dir, dest_name)
                count += 1
            shutil.copy2(file_path, dest_path)
            images.append(dest_path)
            show_thumbnails()

        def remove_images_popup():
            if not images:
                return
            popup = tk.Toplevel(top)
            popup.title('Select Images to Remove')
            popup.geometry('500x450')
            from PIL import Image, ImageTk
            check_vars = []
            popup.thumbs = []  # Store references on popup to prevent garbage collection
            
            # Create scrollable frame
            scroll_frame = ttk.Frame(popup)
            scroll_frame.pack(fill="both", expand=True, padx=10, pady=(10, 5))
            
            canvas = tk.Canvas(scroll_frame, bg='white')
            scrollbar = ttk.Scrollbar(scroll_frame, orient="vertical", command=canvas.yview)
            scrollable_frame = ttk.Frame(canvas)
            
            scrollable_frame.bind(
                "<Configure>",
                lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
            )
            
            canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar.set)
            
            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")
            
            for idx, img_path in enumerate(images):
                row = ttk.Frame(scrollable_frame)
                row.pack(fill=tk.X, pady=4)
                try:
                    img = Image.open(img_path)
                    img.thumbnail((64,64))
                    thumb = ImageTk.PhotoImage(img)
                    popup.thumbs.append(thumb)
                    img_label = tk.Label(row, image=thumb)
                    img_label.pack(side=tk.LEFT, padx=5)
                except Exception:
                    img_label = tk.Label(row, text='[Image Error]', width=8, height=4, bg='gray')
                    img_label.pack(side=tk.LEFT, padx=5)
                var = tk.BooleanVar()
                check = tk.Checkbutton(row, variable=var)
                check.pack(side=tk.LEFT, padx=5)
                # Show filename for clarity
                fname = os.path.basename(img_path)
                tk.Label(row, text=fname).pack(side=tk.LEFT, padx=5)
                check_vars.append(var)
            def confirm_remove():
                to_remove = [i for i, v in enumerate(check_vars) if v.get()]
                if not to_remove:
                    popup.destroy()
                    return
                # Show confirmation popup with previews
                confirm = tk.Toplevel(popup)
                confirm.title('Confirm Removal')
                confirm.geometry('500x300')
                lbl = ttk.Label(confirm, text='These images will be removed. Are you sure?')
                lbl.pack(pady=5)
                confirm.thumbs2 = []
                img_frame = ttk.Frame(confirm)
                img_frame.pack()
                for idx in to_remove:
                    try:
                        img = Image.open(images[idx])
                        img.thumbnail((80,80))
                        thumb = ImageTk.PhotoImage(img)
                        confirm.thumbs2.append(thumb)
                        tk.Label(img_frame, image=thumb).pack(side=tk.LEFT, padx=5)
                    except Exception:
                        tk.Label(img_frame, text='[Image Error]', width=10, height=5, bg='gray').pack(side=tk.LEFT, padx=5)
                        continue
                def do_remove():
                    # Remove in reverse order to avoid index issues
                    for idx in sorted(to_remove, reverse=True):
                        del images[idx]
                    show_thumbnails()
                    confirm.destroy()
                    popup.destroy()
                def cancel():
                    confirm.destroy()
                btns = ttk.Frame(confirm)
                btns.pack(pady=10)
                ttk.Button(btns, text='Yes', command=do_remove).pack(side=tk.LEFT, padx=10)
                ttk.Button(btns, text='No', command=cancel).pack(side=tk.LEFT, padx=10)
            btns = ttk.Frame(popup)
            btns.pack(pady=10)
            ttk.Button(btns, text='OK (Remove Selected)', command=confirm_remove).pack(side=tk.LEFT, padx=10)
            ttk.Button(btns, text='Cancel', command=popup.destroy).pack(side=tk.LEFT, padx=10)

        btn_img_frame = ttk.Frame(images_frame)
        btn_img_frame.pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_img_frame, text='Add Image', command=add_image_file).pack(pady=2)
        ttk.Button(btn_img_frame, text='Take Photo', command=take_photo).pack(pady=2)
        ttk.Button(btn_img_frame, text='Remove Image(s)', command=remove_images_popup).pack(pady=2)

        show_thumbnails()
        
        def take_photo():
            job_img_dir = job_images_dir(self.current_job['name'])
            os.makedirs(job_img_dir, exist_ok=True)
            
            photo_path = self.capture_photo_from_camera(job_img_dir)
            if photo_path:
                images.append(photo_path)
                show_thumbnails()
        
        # Disposal type display
        disposal_type = item.get('disposal_type', 'dispose_only')
        ttk.Label(top, text=f"Disposal Type: {disposal_type.replace('_', ' ').title()}", font=('Arial', 10)).pack(pady=(10,0))
        
        # Disposal fees
        fees_frame = ttk.LabelFrame(top, text='Disposal Costs')
        fees_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # Disposal fee
        disposal_fee_frame = ttk.Frame(fees_frame)
        disposal_fee_frame.pack(fill=tk.X, pady=2)
        ttk.Label(disposal_fee_frame, text='Disposal Fee:').pack(side=tk.LEFT)
        disposal_fee_var = tk.StringVar(value=str(item.get('disposal_fee', '')))
        ttk.Entry(disposal_fee_frame, textvariable=disposal_fee_var, width=15).pack(side=tk.LEFT, padx=5)
        ttk.Label(disposal_fee_frame, text='$').pack(side=tk.LEFT)
        
        # Replacement cost (only if disposal type is dispose_and_replace)
        replacement_fee_frame = ttk.Frame(fees_frame)
        if disposal_type == 'dispose_and_replace':
            replacement_fee_frame.pack(fill=tk.X, pady=2)
            ttk.Label(replacement_fee_frame, text='Replacement Cost:').pack(side=tk.LEFT)
            replacement_fee_var = tk.StringVar(value=str(item.get('replacement_fee', '')))
            ttk.Entry(replacement_fee_frame, textvariable=replacement_fee_var, width=15).pack(side=tk.LEFT, padx=5)
            ttk.Label(replacement_fee_frame, text='$').pack(side=tk.LEFT)
        else:
            replacement_fee_var = tk.StringVar(value='0')
        
        # Estimated value (for insurance/reference)
        ttk.Label(top, text='Estimated Item Value (for reference):').pack(pady=(10,0))
        value_var = tk.StringVar(value=str(item.get('estimated_value', '')))
        ttk.Entry(top, textvariable=value_var, width=20).pack(pady=5)
        
        # Replacement links
        ttk.Label(top, text='Replacement Item Links:').pack(pady=(10,0))
        links_text = tk.Text(top, width=40, height=6)
        links_text.insert('1.0', item.get('replacement_links', ''))
        links_text.pack(pady=5)
        
        # Move to other lists
        move_frame = ttk.LabelFrame(top, text='Move Item')
        move_frame.pack(fill=tk.X, padx=10, pady=5)
        def move_to_main():
            # Save current notes before moving
            item['notes'] = notes_text.get('1.0', 'end').strip()
            item['disposed'] = False
            # Clear disposal-specific values
            item['disposal_type'] = ''
            item['disposal_fee'] = 0.0
            item['replacement_fee'] = 0.0
            item['estimated_value'] = 0.0
            item['replacement_links'] = ''
            item['images'] = images
            save_job(self.current_job)
            top.destroy()
            # Open the item editor for the moved item
            self.item_editor(item, edit_idx=edit_idx)
        def move_to_repair():
            # Clear disposal-specific values before moving to repair
            item['disposal_type'] = ''
            item['disposal_fee'] = 0.0
            item['replacement_fee'] = 0.0
            item['estimated_value'] = 0.0
            item['replacement_links'] = ''
            # Use the repair popup for consistency
            self.show_repair_popup(existing_item=item, edit_idx=edit_idx, source_popup=top)
        ttk.Button(move_frame, text='Move to Main List', command=move_to_main).pack(side=tk.LEFT, padx=5)
        ttk.Button(move_frame, text='Move to Repair List', command=move_to_repair).pack(side=tk.LEFT, padx=5)
        
        def save_disposal():
            try:
                disposal_fee = float(disposal_fee_var.get()) if disposal_fee_var.get().strip() else 0.0
            except ValueError:
                disposal_fee = 0.0
            try:
                replacement_fee = float(replacement_fee_var.get()) if replacement_fee_var.get().strip() else 0.0
            except ValueError:
                replacement_fee = 0.0
            try:
                value = float(value_var.get()) if value_var.get().strip() else None
            except ValueError:
                value = None
            
            item['disposal_fee'] = disposal_fee
            item['replacement_fee'] = replacement_fee
            item['estimated_value'] = value
            item['replacement_links'] = links_text.get('1.0', 'end').strip()
            item['notes'] = notes_text.get('1.0', 'end').strip()  # Save notes
            item['images'] = images
            save_job(self.current_job)
            top.destroy()
            self.show_job_screen()
        
        ttk.Button(top, text='Save', command=save_disposal).pack(pady=10)
        ttk.Button(top, text='Cancel', command=top.destroy).pack()

    def repair_item_editor(self, item, edit_idx):
        import shutil
        top = tk.Toplevel(self)
        top.title('Edit Repair Item')
        top.geometry('600x800')
        top.minsize(600, 800)  # Set minimum size but allow expansion
        top.resizable(True, True)  # Make window resizable
        
        ttk.Label(top, text=f"Item: {item.get('label', 'Unnamed')}", font=('Arial', 12)).pack(pady=10)
        
        # Notes section
        notes_frame = ttk.LabelFrame(top, text='Notes/Description')
        notes_frame.pack(fill=tk.X, padx=10, pady=5)
        notes_text = tk.Text(notes_frame, width=60, height=4)
        notes_text.insert('1.0', item.get('notes', ''))
        notes_text.pack(padx=5, pady=5)
        
        # Images section with full functionality
        from PIL import Image, ImageTk
        images = list(item.get('images', []))
        images_frame = ttk.LabelFrame(top, text='Images')
        images_frame.pack(fill=tk.X, padx=10, pady=5)
        # Store references to thumbnails to prevent garbage collection
        image_thumbs = []
        thumb_size = (64, 64)

        thumbs_canvas = tk.Canvas(images_frame, width=350, height=80, bg='white', scrollregion=(0,0,1000,80))
        thumbs_canvas.pack(side=tk.LEFT, padx=5, pady=5, fill=tk.X, expand=True)
        thumbs_scroll = ttk.Scrollbar(images_frame, orient='horizontal', command=thumbs_canvas.xview)
        thumbs_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        thumbs_canvas.configure(xscrollcommand=thumbs_scroll.set)

        def show_thumbnails():
            thumbs_canvas.delete('all')
            image_thumbs.clear()
            for idx, img_path in enumerate(images):
                try:
                    img = Image.open(img_path)
                    img.thumbnail(thumb_size)
                    thumb = ImageTk.PhotoImage(img)
                    image_thumbs.append(thumb)
                    x = 10 + idx * (thumb_size[0] + 10)
                    img_id = thumbs_canvas.create_image(x, 10, anchor='nw', image=thumb)
                    # Add click event
                    def make_callback(path=img_path):
                        return lambda e: self.preview_image(path, top)
                    thumbs_canvas.tag_bind(img_id, '<Button-1>', make_callback())
                except Exception:
                    continue

        def add_image_file():
            file_path = filedialog.askopenfilename(filetypes=[('Image Files', '*.png;*.jpg;*.jpeg;*.bmp;*.gif')])
            if not file_path:
                return
            job_img_dir = job_images_dir(self.current_job['name'])
            os.makedirs(job_img_dir, exist_ok=True)
            dest_name = os.path.basename(file_path)
            dest_path = os.path.join(job_img_dir, dest_name)
            # Avoid overwrite
            base, ext = os.path.splitext(dest_name)
            count = 1
            while os.path.exists(dest_path):
                dest_name = f"{base}_{count}{ext}"
                dest_path = os.path.join(job_img_dir, dest_name)
                count += 1
            shutil.copy2(file_path, dest_path)
            images.append(dest_path)
            show_thumbnails()

        def remove_images_popup():
            if not images:
                return
            popup = tk.Toplevel(top)
            popup.title('Select Images to Remove')
            popup.geometry('500x450')
            from PIL import Image, ImageTk
            check_vars = []
            popup.thumbs = []  # Store references on popup to prevent garbage collection
            
            # Create scrollable frame
            scroll_frame = ttk.Frame(popup)
            scroll_frame.pack(fill="both", expand=True, padx=10, pady=(10, 5))
            
            canvas = tk.Canvas(scroll_frame, bg='white')
            scrollbar = ttk.Scrollbar(scroll_frame, orient="vertical", command=canvas.yview)
            scrollable_frame = ttk.Frame(canvas)
            
            scrollable_frame.bind(
                "<Configure>",
                lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
            )
            
            canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar.set)
            
            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")
            
            for idx, img_path in enumerate(images):
                row = ttk.Frame(scrollable_frame)
                row.pack(fill=tk.X, pady=4)
                try:
                    img = Image.open(img_path)
                    img.thumbnail((64,64))
                    thumb = ImageTk.PhotoImage(img)
                    popup.thumbs.append(thumb)
                    img_label = tk.Label(row, image=thumb)
                    img_label.pack(side=tk.LEFT, padx=5)
                except Exception:
                    img_label = tk.Label(row, text='[Image Error]', width=8, height=4, bg='gray')
                    img_label.pack(side=tk.LEFT, padx=5)
                var = tk.BooleanVar()
                check = tk.Checkbutton(row, variable=var)
                check.pack(side=tk.LEFT, padx=5)
                # Show filename for clarity
                fname = os.path.basename(img_path)
                tk.Label(row, text=fname).pack(side=tk.LEFT, padx=5)
                check_vars.append(var)
            def confirm_remove():
                to_remove = [i for i, v in enumerate(check_vars) if v.get()]
                if not to_remove:
                    popup.destroy()
                    return
                # Show confirmation popup with previews
                confirm = tk.Toplevel(popup)
                confirm.title('Confirm Removal')
                confirm.geometry('500x300')
                lbl = ttk.Label(confirm, text='These images will be removed. Are you sure?')
                lbl.pack(pady=5)
                confirm.thumbs2 = []
                img_frame = ttk.Frame(confirm)
                img_frame.pack()
                for idx in to_remove:
                    try:
                        img = Image.open(images[idx])
                        img.thumbnail((80,80))
                        thumb = ImageTk.PhotoImage(img)
                        confirm.thumbs2.append(thumb)
                        tk.Label(img_frame, image=thumb).pack(side=tk.LEFT, padx=5)
                    except Exception:
                        tk.Label(img_frame, text='[Image Error]', width=10, height=5, bg='gray').pack(side=tk.LEFT, padx=5)
                        continue
                def do_remove():
                    # Remove in reverse order to avoid index issues
                    for idx in sorted(to_remove, reverse=True):
                        del images[idx]
                    show_thumbnails()
                    confirm.destroy()
                    popup.destroy()
                def cancel():
                    confirm.destroy()
                btns = ttk.Frame(confirm)
                btns.pack(pady=10)
                ttk.Button(btns, text='Yes', command=do_remove).pack(side=tk.LEFT, padx=10)
                ttk.Button(btns, text='No', command=cancel).pack(side=tk.LEFT, padx=10)
            btns = ttk.Frame(popup)
            btns.pack(pady=10)
            ttk.Button(btns, text='OK (Remove Selected)', command=confirm_remove).pack(side=tk.LEFT, padx=10)
            ttk.Button(btns, text='Cancel', command=popup.destroy).pack(side=tk.LEFT, padx=10)

        btn_img_frame = ttk.Frame(images_frame)
        btn_img_frame.pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_img_frame, text='Add Image', command=add_image_file).pack(pady=2)
        ttk.Button(btn_img_frame, text='Take Photo', command=take_photo).pack(pady=2)
        ttk.Button(btn_img_frame, text='Remove Image(s)', command=remove_images_popup).pack(pady=2)

        show_thumbnails()
        
        def take_photo():
            job_img_dir = job_images_dir(self.current_job['name'])
            os.makedirs(job_img_dir, exist_ok=True)
            
            photo_path = self.capture_photo_from_camera(job_img_dir)
            if photo_path:
                images.append(photo_path)
                show_thumbnails()
        
        # Repair value
        ttk.Label(top, text='Estimated Repair Cost:').pack(pady=(10,0))
        value_var = tk.StringVar(value=str(item.get('repair_value', '')))
        ttk.Entry(top, textvariable=value_var, width=20).pack(pady=5)
        
        # Actual repair cost
        ttk.Label(top, text='Actual Repair Cost:').pack()
        actual_var = tk.StringVar(value=str(item.get('actual_repair_cost', '')))
        ttk.Entry(top, textvariable=actual_var, width=20).pack(pady=5)
        
        # Repair invoice
        ttk.Label(top, text='Repair Invoice (file path):').pack(pady=(10,0))
        invoice_var = tk.StringVar(value=item.get('repair_invoice', ''))
        invoice_frame = ttk.Frame(top)
        invoice_frame.pack()
        ttk.Entry(invoice_frame, textvariable=invoice_var, width=30).pack(side=tk.LEFT)
        def browse_invoice():
            file_path = filedialog.askopenfilename(filetypes=[('PDF Files', '*.pdf'), ('All Files', '*.*')])
            if file_path:
                invoice_var.set(file_path)
        ttk.Button(invoice_frame, text='Browse', command=browse_invoice).pack(side=tk.LEFT, padx=5)
        
        # Replacement parts links
        ttk.Label(top, text='Replacement Parts Links:').pack(pady=(10,0))
        parts_text = tk.Text(top, width=40, height=4)
        parts_text.insert('1.0', item.get('replacement_parts', ''))
        parts_text.pack(pady=5)
        
        # Move to other lists
        move_frame = ttk.LabelFrame(top, text='Move Item')
        move_frame.pack(fill=tk.X, padx=10, pady=5)
        def move_to_main():
            # Save current notes before moving
            item['notes'] = notes_text.get('1.0', 'end').strip()
            item['repaired'] = False
            # Clear repair-specific values
            item['repair_value'] = 0.0
            item['actual_repair_cost'] = 0.0
            item['repair_invoice'] = ''
            item['replacement_parts'] = ''
            item['images'] = images
            save_job(self.current_job)
            top.destroy()
            # Open the item editor for the moved item
            self.item_editor(item, edit_idx=edit_idx)
        def move_to_disposal():
            # Clear repair-specific values before moving to disposal
            item['repair_value'] = 0.0
            item['actual_repair_cost'] = 0.0
            item['repair_invoice'] = ''
            item['replacement_parts'] = ''
            # Use the disposal popup for consistency
            self.show_disposal_popup(existing_item=item, edit_idx=edit_idx, source_popup=top)
        ttk.Button(move_frame, text='Move to Main List', command=move_to_main).pack(side=tk.LEFT, padx=5)
        ttk.Button(move_frame, text='Move to Disposal List', command=move_to_disposal).pack(side=tk.LEFT, padx=5)
        
        def save_repair():
            try:
                value = float(value_var.get()) if value_var.get().strip() else None
            except ValueError:
                value = None
            try:
                actual = float(actual_var.get()) if actual_var.get().strip() else None
            except ValueError:
                actual = None
            item['repair_value'] = value
            item['actual_repair_cost'] = actual
            item['repair_invoice'] = invoice_var.get().strip()
            item['replacement_parts'] = parts_text.get('1.0', 'end').strip()
            item['notes'] = notes_text.get('1.0', 'end').strip()  # Save notes
            item['images'] = images
            save_job(self.current_job)
            top.destroy()
            self.show_job_screen()
        
        ttk.Button(top, text='Save', command=save_repair).pack(pady=10)
        ttk.Button(top, text='Cancel', command=top.destroy).pack()

    def item_editor(self, item=None, edit_idx=None):
        import shutil
        top = tk.Toplevel(self)
        top.title('Edit Item' if item else 'Add Item')
        top.geometry('700x600')  # Set initial size
        top.minsize(700, 600)  # Set minimum size but allow expansion
        top.resizable(True, True)  # Make window resizable
        
        # Label
        ttk.Label(top, text='Item Label:').grid(row=0, column=0, sticky='e', padx=5, pady=5)
        label_var = tk.StringVar(value=item.get('label', '') if item else '')
        label_entry = ttk.Entry(top, textvariable=label_var, width=30)
        label_entry.grid(row=0, column=1, padx=5, pady=5)
        # Statuses (removed 'disposed' and 'repaired' as they're handled separately)
        statuses = ['cleaned', 'packed', 'stored']
        status_vars = {s: tk.BooleanVar(value=(item.get(s, False) if item else False)) for s in statuses}
        
        # Pricing section (removed disposal from costs)
        pricing_frame = ttk.LabelFrame(top, text='Costs')
        pricing_frame.grid(row=2, column=0, columnspan=5, padx=5, pady=5, sticky='ew')
        pricing = self.current_job.get('pricing', {})
        price_vars = {}
        price_entries = {}
        costs = ['cleaning', 'storage', 'packing']  # Removed disposal
        
        def update_price_state():
            # Enable/disable price fields based on corresponding checkboxes
            price_entries['cleaning'].config(state='normal' if status_vars['cleaned'].get() else 'disabled')
            price_entries['storage'].config(state='normal' if status_vars['stored'].get() else 'disabled')
            price_entries['packing'].config(state='normal' if status_vars['packed'].get() else 'disabled')
            
            # Auto-fill with default if enabled and empty
            if status_vars['cleaned'].get() and not price_vars['cleaning'].get():
                price_vars['cleaning'].set(str(pricing.get('cleaning', 0.0)))
            if status_vars['stored'].get() and not price_vars['storage'].get():
                price_vars['storage'].set(str(pricing.get('storage', 0.0)))
            if status_vars['packed'].get() and not price_vars['packing'].get():
                price_vars['packing'].set(str(pricing.get('packing', 0.0)))
        
        for i, cost in enumerate(costs):
            ttk.Label(pricing_frame, text=f'{cost.capitalize()}:').grid(row=0, column=i*2, padx=2)
            var = tk.StringVar(value=str(item.get(f'{cost}_cost', '') if item and item.get(f'{cost}_cost', 0) > 0 else ''))
            price_vars[cost] = var
            entry = ttk.Entry(pricing_frame, textvariable=var, width=8, state='disabled')
            entry.grid(row=0, column=i*2+1, padx=2)
            price_entries[cost] = entry
        
        # Bind status checkboxes to update price fields (create checkboxes after defining update function)
        checkbox_frame = ttk.Frame(top)
        checkbox_frame.grid(row=1, column=0, columnspan=5, padx=2, pady=5)
        for i, s in enumerate(statuses):
            cb = ttk.Checkbutton(checkbox_frame, text=s.capitalize(), variable=status_vars[s], command=update_price_state)
            cb.grid(row=0, column=i, padx=2)
        
        # Initial state update
        update_price_state()
        
        # Notes
        ttk.Label(top, text='Notes:').grid(row=3, column=0, sticky='ne', padx=5, pady=5)
        notes_text = tk.Text(top, width=40, height=4)
        if item:
            notes_text.insert('1.0', item.get('notes', ''))
        notes_text.grid(row=3, column=1, columnspan=4, padx=5, pady=5)

        # Images

        from PIL import Image, ImageTk
        images = list(item.get('images', [])) if item else []
        images_frame = ttk.LabelFrame(top, text='Images')
        images_frame.grid(row=4, column=0, columnspan=5, padx=5, pady=5, sticky='ew')
        # Store references to thumbnails to prevent garbage collection
        image_thumbs = []
        thumb_size = (64, 64)

        thumbs_canvas = tk.Canvas(images_frame, width=350, height=80, bg='white', scrollregion=(0,0,1000,80))
        thumbs_canvas.pack(side=tk.LEFT, padx=5, pady=5, fill=tk.X, expand=True)
        thumbs_scroll = ttk.Scrollbar(images_frame, orient='horizontal', command=thumbs_canvas.xview)
        thumbs_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        thumbs_canvas.configure(xscrollcommand=thumbs_scroll.set)

        def show_thumbnails():
            thumbs_canvas.delete('all')
            image_thumbs.clear()
            for idx, img_path in enumerate(images):
                try:
                    img = Image.open(img_path)
                    img.thumbnail(thumb_size)
                    thumb = ImageTk.PhotoImage(img)
                    image_thumbs.append(thumb)
                    x = 10 + idx * (thumb_size[0] + 10)
                    img_id = thumbs_canvas.create_image(x, 10, anchor='nw', image=thumb)
                    # Add click event
                    def make_callback(path=img_path):
                        return lambda e: preview_image(path)
                    thumbs_canvas.tag_bind(img_id, '<Button-1>', make_callback())
                except Exception:
                    continue

        def preview_image(img_path):
            try:
                img = Image.open(img_path)
                win = tk.Toplevel(top)
                win.title('Image Preview')
                img.thumbnail((600, 600))
                img_tk = ImageTk.PhotoImage(img)
                lbl = tk.Label(win, image=img_tk)
                lbl.image = img_tk
                lbl.pack()
            except Exception as e:
                messagebox.showerror('Error', f'Cannot open image: {e}')

        def add_image_file():
            file_path = filedialog.askopenfilename(filetypes=[('Image Files', '*.png;*.jpg;*.jpeg;*.bmp;*.gif')])
            if not file_path:
                return
            job_img_dir = job_images_dir(self.current_job['name'])
            os.makedirs(job_img_dir, exist_ok=True)
            dest_name = os.path.basename(file_path)
            dest_path = os.path.join(job_img_dir, dest_name)
            # Avoid overwrite
            base, ext = os.path.splitext(dest_name)
            count = 1
            while os.path.exists(dest_path):
                dest_name = f"{base}_{count}{ext}"
                dest_path = os.path.join(job_img_dir, dest_name)
                count += 1
            shutil.copy2(file_path, dest_path)
            images.append(dest_path)
            show_thumbnails()

        def take_photo():
            job_img_dir = job_images_dir(self.current_job['name'])
            os.makedirs(job_img_dir, exist_ok=True)
            
            photo_path = self.capture_photo_from_camera(job_img_dir)
            if photo_path:
                images.append(photo_path)
                show_thumbnails()

        def remove_images_popup():
            if not images:
                return
            popup = tk.Toplevel(top)
            popup.title('Select Images to Remove')
            popup.geometry('500x450')
            from PIL import Image, ImageTk
            check_vars = []
            popup.thumbs = []  # Store references on popup to prevent garbage collection
            
            # Create scrollable frame
            scroll_frame = ttk.Frame(popup)
            scroll_frame.pack(fill="both", expand=True, padx=10, pady=(10, 5))
            
            canvas = tk.Canvas(scroll_frame, bg='white')
            scrollbar = ttk.Scrollbar(scroll_frame, orient="vertical", command=canvas.yview)
            scrollable_frame = ttk.Frame(canvas)
            
            scrollable_frame.bind(
                "<Configure>",
                lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
            )
            
            canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar.set)
            
            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")
            
            for idx, img_path in enumerate(images):
                row = ttk.Frame(scrollable_frame)
                row.pack(fill=tk.X, pady=4)
                try:
                    img = Image.open(img_path)
                    img.thumbnail((64,64))
                    thumb = ImageTk.PhotoImage(img)
                    popup.thumbs.append(thumb)
                    img_label = tk.Label(row, image=thumb)
                    img_label.pack(side=tk.LEFT, padx=5)
                except Exception:
                    img_label = tk.Label(row, text='[Image Error]', width=8, height=4, bg='gray')
                    img_label.pack(side=tk.LEFT, padx=5)
                var = tk.BooleanVar()
                check = tk.Checkbutton(row, variable=var)
                check.pack(side=tk.LEFT, padx=5)
                # Show filename for clarity
                fname = os.path.basename(img_path)
                tk.Label(row, text=fname).pack(side=tk.LEFT, padx=5)
                check_vars.append(var)
            def confirm_remove():
                to_remove = [i for i, v in enumerate(check_vars) if v.get()]
                if not to_remove:
                    popup.destroy()
                    return
                # Show confirmation popup with previews
                confirm = tk.Toplevel(popup)
                confirm.title('Confirm Removal')
                confirm.geometry('500x300')
                lbl = ttk.Label(confirm, text='These images will be removed. Are you sure?')
                lbl.pack(pady=5)
                confirm.thumbs2 = []
                img_frame = ttk.Frame(confirm)
                img_frame.pack()
                for idx in to_remove:
                    try:
                        img = Image.open(images[idx])
                        img.thumbnail((80,80))
                        thumb = ImageTk.PhotoImage(img)
                        confirm.thumbs2.append(thumb)
                        tk.Label(img_frame, image=thumb).pack(side=tk.LEFT, padx=5)
                    except Exception:
                        tk.Label(img_frame, text='[Image Error]', width=10, height=5, bg='gray').pack(side=tk.LEFT, padx=5)
                        continue
                def do_remove():
                    # Remove in reverse order to avoid index issues
                    for idx in sorted(to_remove, reverse=True):
                        del images[idx]
                    show_thumbnails()
                    confirm.destroy()
                    popup.destroy()
                def cancel():
                    confirm.destroy()
                btns = ttk.Frame(confirm)
                btns.pack(pady=10)
                ttk.Button(btns, text='Yes', command=do_remove).pack(side=tk.LEFT, padx=10)
                ttk.Button(btns, text='No', command=cancel).pack(side=tk.LEFT, padx=10)
            btns = ttk.Frame(popup)
            btns.pack(pady=10)
            ttk.Button(btns, text='OK (Remove Selected)', command=confirm_remove).pack(side=tk.LEFT, padx=10)
            ttk.Button(btns, text='Cancel', command=popup.destroy).pack(side=tk.LEFT, padx=10)

        btn_img_frame = ttk.Frame(images_frame)
        btn_img_frame.pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_img_frame, text='Add Image', command=add_image_file).pack(pady=2)
        ttk.Button(btn_img_frame, text='Take Photo', command=take_photo).pack(pady=2)
        ttk.Button(btn_img_frame, text='Remove Image(s)', command=remove_images_popup).pack(pady=2)

        show_thumbnails()

        # Save button
        def save_item_with_status(target_list=None, disposal_type=None):
            new_item = {
                'label': label_var.get().strip(),
                'notes': notes_text.get('1.0', 'end').strip(),
                'images': images,
            }
            for s in statuses:
                new_item[s] = status_vars[s].get()
            
            # Set list-specific flags
            if target_list == 'disposed':
                new_item['disposed'] = True
                new_item['disposal_type'] = disposal_type
            elif target_list == 'repaired':
                new_item['repaired'] = True
            
            # Only save costs for checked services (removed disposal from here)
            cost_mapping = {'cleaning': 'cleaned', 'storage': 'stored', 'packing': 'packed'}
            for cost, status in cost_mapping.items():
                if status_vars[status].get():  # Only if the service is checked
                    try:
                        new_item[f'{cost}_cost'] = float(price_vars[cost].get()) if price_vars[cost].get().strip() else 0.0
                    except ValueError:
                        new_item[f'{cost}_cost'] = 0.0
                else:
                    new_item[f'{cost}_cost'] = 0.0  # Set to 0 if service not checked
            
            job = self.current_job
            if edit_idx is not None:
                job['items'][edit_idx] = new_item
            else:
                job['items'].append(new_item)
            
            save_job(job)
            top.destroy()
            self.show_job_screen()
        
        def save_item():
            save_item_with_status()
        
        def move_to_disposal():
            # Store temporary data for the popup
            self._temp_item_data = {
                'label': label_var.get().strip(),
                'notes': notes_text.get('1.0', 'end').strip(),
                'images': images,
                'statuses': statuses,
                'status_vars': {s: status_vars[s].get() for s in statuses},
                'costs': {}
            }
            
            # Store costs only for checked services
            cost_mapping = {'cleaning': 'cleaned', 'storage': 'stored', 'packing': 'packed'}
            for cost, status in cost_mapping.items():
                if status_vars[status].get():
                    try:
                        self._temp_item_data['costs'][f'{cost}_cost'] = float(price_vars[cost].get()) if price_vars[cost].get().strip() else 0.0
                    except ValueError:
                        self._temp_item_data['costs'][f'{cost}_cost'] = 0.0
                else:
                    self._temp_item_data['costs'][f'{cost}_cost'] = 0.0
            
            # Use the disposal popup
            self.show_disposal_popup(edit_idx=edit_idx, source_popup=top)
        
        def move_to_repair():
            # Store temporary data for the popup
            self._temp_item_data = {
                'label': label_var.get().strip(),
                'notes': notes_text.get('1.0', 'end').strip(),
                'images': images,
                'statuses': statuses,
                'status_vars': {s: status_vars[s].get() for s in statuses},
                'costs': {}
            }
            
            # Store costs only for checked services
            cost_mapping = {'cleaning': 'cleaned', 'storage': 'stored', 'packing': 'packed'}
            for cost, status in cost_mapping.items():
                if status_vars[status].get():
                    try:
                        self._temp_item_data['costs'][f'{cost}_cost'] = float(price_vars[cost].get()) if price_vars[cost].get().strip() else 0.0
                    except ValueError:
                        self._temp_item_data['costs'][f'{cost}_cost'] = 0.0
                else:
                    self._temp_item_data['costs'][f'{cost}_cost'] = 0.0
            
            # Use the repair popup
            self.show_repair_popup(edit_idx=edit_idx, source_popup=top)
        
        # Multiple save options
        save_frame = ttk.Frame(top)
        save_frame.grid(row=5, column=0, columnspan=5, pady=10)
        ttk.Button(save_frame, text='Save to Main List', command=save_item).pack(side=tk.LEFT, padx=5)
        ttk.Button(save_frame, text='Add to Disposal', command=move_to_disposal).pack(side=tk.LEFT, padx=5)
        ttk.Button(save_frame, text='Add to Repairs', command=move_to_repair).pack(side=tk.LEFT, padx=5)
        ttk.Button(save_frame, text='Cancel', command=top.destroy).pack(side=tk.LEFT, padx=5)

    def delete_item_from_main(self):
        """Delete an item from the main list with confirmation"""
        idx = self.items_listbox.curselection()
        if not idx:
            messagebox.showwarning('No Selection', 'Please select an item to delete.')
            return
        
        job = self.current_job
        # Get items that are NOT disposed or repaired (main list items)
        items = sorted([item for item in job['items'] if not item.get('disposed', False) and not item.get('repaired', False)], key=lambda x: x.get('label', ''))
        if idx[0] >= len(items):
            messagebox.showerror('Error', 'Invalid item selection.')
            return
            
        item = items[idx[0]]
        item_name = item.get('label', 'Unnamed Item')
        
        # Confirmation dialog
        result = messagebox.askyesno('Confirm Delete', f'Are you sure you want to delete this item?\n\n"{item_name}"')
        if result:
            # Find the item in the original job items list and remove it
            job['items'] = [i for i in job['items'] if i != item]
            save_job(job)
            self.show_job_screen()
            messagebox.showinfo('Deleted', f'Item "{item_name}" has been deleted.')

    def delete_item_from_disposal(self):
        """Delete an item from the disposal list with confirmation"""
        idx = self.disposal_listbox.curselection()
        if not idx:
            messagebox.showwarning('No Selection', 'Please select an item to delete.')
            return
        
        job = self.current_job
        disposal_items = [item for item in job['items'] if item.get('disposed', False)]
        if idx[0] >= len(disposal_items):
            messagebox.showerror('Error', 'Invalid item selection.')
            return
            
        item = disposal_items[idx[0]]
        item_name = item.get('label', 'Unnamed Item')
        disposal_type = item.get('disposal_type', 'dispose_only').replace('_', ' ').title()
        
        # Confirmation dialog with more details
        result = messagebox.askyesno('Confirm Delete', f'Are you sure you want to delete this disposal item?\n\nItem: "{item_name}"\nType: {disposal_type}')
        if result:
            # Find the item in the original job items list and remove it
            job['items'] = [i for i in job['items'] if i != item]
            save_job(job)
            self.show_job_screen()
            messagebox.showinfo('Deleted', f'Disposal item "{item_name}" has been deleted.')

    def delete_item_from_repair(self):
        """Delete an item from the repair list with confirmation"""
        idx = self.repair_listbox.curselection()
        if not idx:
            messagebox.showwarning('No Selection', 'Please select an item to delete.')
            return
        
        job = self.current_job
        repair_items = [item for item in job['items'] if item.get('repaired', False)]
        if idx[0] >= len(repair_items):
            messagebox.showerror('Error', 'Invalid item selection.')
            return
            
        item = repair_items[idx[0]]
        item_name = item.get('label', 'Unnamed Item')
        repair_cost = item.get('repair_value', 'N/A')
        
        # Confirmation dialog with more details
        result = messagebox.askyesno('Confirm Delete', f'Are you sure you want to delete this repair item?\n\nItem: "{item_name}"\nEstimated Cost: ${repair_cost}')
        if result:
            # Find the item in the original job items list and remove it
            job['items'] = [i for i in job['items'] if i != item]
            save_job(job)
            self.show_job_screen()
            messagebox.showinfo('Deleted', f'Repair item "{item_name}" has been deleted.')

    def new_job(self):
        def save_new():
            name = entry.get().strip()
            if not name:
                messagebox.showerror('Error', 'Job name required.')
                return
            # Create job images dir
            os.makedirs(job_images_dir(name), exist_ok=True)
            job = {'name': name, 'items': []}
            save_job(job)
            top.destroy()
            self.create_main_screen()
        top = tk.Toplevel(self)
        top.title('New Job')
        top.geometry('300x150')  # Set initial size
        top.minsize(300, 150)  # Set minimum size but allow expansion
        top.resizable(True, True)  # Make window resizable
        ttk.Label(top, text='Job Name:').pack(padx=10, pady=5)
        entry = ttk.Entry(top, width=30)
        entry.pack(padx=10, pady=5)
        ttk.Button(top, text='Create', command=save_new).pack(pady=10)

    def import_job(self):
        file_path = filedialog.askopenfilename(filetypes=[('JSON Files', '*.json')])
        if not file_path:
            return
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                job = json.load(f)
            if 'name' in job and 'items' in job:
                # Create job images dir if not exists
                os.makedirs(job_images_dir(job['name']), exist_ok=True)
                save_job(job)
                self.create_main_screen()
                messagebox.showinfo('Success', 'Job imported.')
            else:
                messagebox.showerror('Error', 'Invalid job format.')
        except Exception as e:
            messagebox.showerror('Error', f'Failed to import: {e}')

    def get_available_cameras(self):
        """Get list of available camera devices"""
        available = []
        try:
            import cv2
            import os
            # Suppress opencv error messages
            os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
            
            # Try to detect cameras (usually 0-3 are common)
            for i in range(4):
                try:
                    cap = cv2.VideoCapture(i)
                    # Check if camera is actually accessible
                    ret, frame = cap.read()
                    if ret and cap.isOpened():
                        available.append(f"Camera {i}")
                    cap.release()
                except Exception:
                    # Skip cameras that cause errors
                    continue
        except ImportError:
            # If opencv not available, just show default
            available = ["Camera 0"]
        
        if not available:
            available = ["No cameras detected"]
        
        return available
    
    def test_camera_preview(self, camera_index):
        """Test camera preview in a popup window"""
        try:
            import cv2
            import os
            
            # Suppress opencv error messages
            os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
            
            cap = cv2.VideoCapture(camera_index)
            
            if not cap.isOpened():
                messagebox.showerror('Error', f'Cannot open camera {camera_index}')
                return
            
            # Take a test frame
            ret, frame = cap.read()
            if ret:
                # Convert BGR to RGB
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # Create preview window
                preview_window = tk.Toplevel(self)
                preview_window.title(f'Camera {camera_index} Test')
                preview_window.geometry('400x300')
                preview_window.resizable(True, True)
                
                # Convert to PIL and display
                from PIL import Image, ImageTk
                pil_image = Image.fromarray(frame_rgb)
                pil_image.thumbnail((380, 280))
                photo = ImageTk.PhotoImage(pil_image)
                
                label = tk.Label(preview_window, image=photo)
                label.image = photo  # Keep a reference
                label.pack(expand=True)
                
                ttk.Button(preview_window, text='Close', command=preview_window.destroy).pack(pady=5)
            else:
                messagebox.showerror('Error', 'Failed to capture from camera')
            
            cap.release()
            
        except ImportError:
            messagebox.showerror('Error', 'Camera functionality requires opencv-python package')
        except Exception as e:
            messagebox.showerror('Error', f'Camera test failed: {e}')

    def capture_photo_from_camera(self, save_dir):
        """Capture a photo from camera and save to specified directory"""
        try:
            import cv2
            from PIL import Image
            import os
            
            # Suppress opencv error messages
            os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
            
            # Get camera device from settings
            job = self.current_job
            camera_index = job.get('camera_settings', {}).get('selected_device', 0)
            
            cap = cv2.VideoCapture(camera_index)
            
            if not cap.isOpened():
                messagebox.showerror('Error', f'Cannot open camera {camera_index}')
                return None
            
            # Create camera capture window
            capture_window = tk.Toplevel(self)
            capture_window.title('Camera Capture')
            capture_window.geometry('640x520')
            capture_window.resizable(True, True)
            
            # Instructions
            ttk.Label(capture_window, text='Position your item and click "Capture" when ready').pack(pady=5)
            
            # Preview frame
            preview_frame = tk.Frame(capture_window)
            preview_frame.pack(expand=True, fill=tk.BOTH, padx=10, pady=5)
            
            preview_label = tk.Label(preview_frame)
            preview_label.pack()
            
            captured_photo = None
            
            def update_preview():
                ret, frame = cap.read()
                if ret:
                    # Convert BGR to RGB
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    
                    # Convert to PIL and resize for preview
                    from PIL import ImageTk
                    pil_image = Image.fromarray(frame_rgb)
                    pil_image.thumbnail((600, 400))
                    photo = ImageTk.PhotoImage(pil_image)
                    
                    preview_label.configure(image=photo)
                    preview_label.image = photo
                
                # Schedule next update
                if capture_window.winfo_exists():
                    capture_window.after(30, update_preview)
            
            def capture_photo():
                nonlocal captured_photo
                ret, frame = cap.read()
                if ret:
                    # Convert BGR to RGB
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    pil_image = Image.fromarray(frame_rgb)
                    
                    # Generate filename with timestamp
                    import time
                    timestamp = int(time.time())
                    filename = f"camera_photo_{timestamp}.jpg"
                    filepath = os.path.join(save_dir, filename)
                    
                    # Save photo
                    pil_image.save(filepath, 'JPEG', quality=95)
                    captured_photo = filepath
                    
                    messagebox.showinfo('Success', f'Photo saved as {filename}')
                    cleanup_and_close()
                else:
                    messagebox.showerror('Error', 'Failed to capture photo')
            
            def cleanup_and_close():
                cap.release()
                capture_window.destroy()
            
            # Button frame
            button_frame = tk.Frame(capture_window)
            button_frame.pack(pady=10)
            
            ttk.Button(button_frame, text='Capture Photo', command=capture_photo).pack(side=tk.LEFT, padx=5)
            ttk.Button(button_frame, text='Cancel', command=cleanup_and_close).pack(side=tk.LEFT, padx=5)
            
            # Handle window close
            capture_window.protocol("WM_DELETE_WINDOW", cleanup_and_close)
            
            # Start preview
            update_preview()
            
            # Wait for window to close
            capture_window.wait_window()
            
            return captured_photo
            
        except ImportError:
            messagebox.showerror('Error', 'Camera functionality requires opencv-python package')
            return None
        except Exception as e:
            messagebox.showerror('Error', f'Camera capture failed: {e}')
            return None

    def export_job(self):
        """Export selected job to Excel spreadsheet"""
        idx = self.jobs_listbox.curselection()
        if not idx:
            messagebox.showinfo('Info', 'Please select a job to export.')
            return
        
        selected_job = self.jobs[idx[0]]
        
        # Generate filename
        filename = export_job.get_job_export_filename(selected_job['name'])
        
        # Ask user where to save the file
        output_path = filedialog.asksaveasfilename(
            title="Save Job Export",
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx"), ("All files", "*.*")],
            initialdir=EXPORT_DIR,
            initialfile=filename
        )
        
        if not output_path:
            return
        
        # Show progress dialog
        progress_window = tk.Toplevel(self)
        progress_window.title('Exporting Job')
        progress_window.geometry('300x100')
        progress_window.resizable(False, False)
        progress_window.grab_set()
        
        # Center the progress window
        progress_window.transient(self)
        progress_window.update_idletasks()
        width = progress_window.winfo_width()
        height = progress_window.winfo_height()
        x = (progress_window.winfo_screenwidth() // 2) - (width // 2)
        y = (progress_window.winfo_screenheight() // 2) - (height // 2)
        progress_window.geometry(f'+{x}+{y}')
        
        ttk.Label(progress_window, text=f'Exporting job: {selected_job["name"]}...').pack(pady=10)
        progress_bar = ttk.Progressbar(progress_window, mode='indeterminate')
        progress_bar.pack(pady=10, padx=20, fill=tk.X)
        progress_bar.start()
        
        def do_export():
            try:
                success = export_job.export_job_to_excel(selected_job, output_path)
                
                # Close progress window on main thread
                self.after(0, lambda: progress_window.destroy())
                
                if success:
                    self.after(0, lambda: messagebox.showinfo(
                        'Export Complete', 
                        f'Job "{selected_job["name"]}" has been exported successfully!\n\n'
                        f'Excel file: {output_path}\n'
                        f'Images folder: {selected_job["name"]}_Images\n\n'
                        f'The Excel file contains thumbnail images and the images folder contains '
                        f'full-size images organized by category and item.'
                    ))
                    
                    # Ask if user wants to open the file
                    self.after(0, lambda: self.ask_open_export(output_path))
                else:
                    self.after(0, lambda: messagebox.showerror(
                        'Export Failed', 
                        'Failed to export job. Please check the error message.'
                    ))
                    
            except Exception as e:
                self.after(0, lambda: progress_window.destroy())
                self.after(0, lambda: messagebox.showerror(
                    'Export Error', 
                    f'An error occurred during export: {str(e)}'
                ))
        
        # Start export in a separate thread to prevent UI freezing
        threading.Thread(target=do_export, daemon=True).start()
    
    def ask_open_export(self, file_path):
        """Ask user if they want to open the exported file"""
        response = messagebox.askyesno(
            'Open Export', 
            'Would you like to open the exported file now?'
        )
        
        if response:
            try:
                import subprocess
                import sys
                
                if sys.platform.startswith('win'):
                    os.startfile(file_path)
                elif sys.platform.startswith('darwin'):  # macOS
                    subprocess.call(['open', file_path])
                else:  # Linux
                    subprocess.call(['xdg-open', file_path])
                    
            except Exception as e:
                messagebox.showerror(
                    'Error Opening File', 
                    f'Could not open the exported file: {str(e)}\n\n'
                    f'File location: {file_path}'
                )

if __name__ == '__main__':
    app = InventoryApp()
    app.mainloop()
