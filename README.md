# Inventory Management System

A comprehensive inventory management application with camera integration and Excel export capabilities.

## Features

- **Camera Integration**: Take photos directly in the app using your device's camera
- **Item Management**: Add, edit, and organize inventory items with detailed information
- **Excel Export**: Export inventory data to Excel with embedded images and organized folder structure
- **Image Organization**: Automatically organizes images in structured folders for easy sharing
- **Multiple Categories**: Support for main inventory, disposal items, and repair items
- **Cost Tracking**: Track cleaning, storage, packing, disposal, and repair costs
- **Progress Tracking**: Visual progress dialogs for export operations
- **Auto-open**: Automatically opens exported Excel files and folder locations
- **Data Persistence**: Saves job data in JSON format for easy backup and transfer
- **Multi-image Support**: Add multiple photos per item with automatic thumbnail generation

## Requirements

- Windows 10/11 (primary platform)
- Python 3.8+ (for development - tested with Python 3.13)
- Camera/webcam (optional, for taking photos)

## Installation

### Option 1: Download Executable (Recommended)
1. Download `InventoryManager.exe` from the releases section
2. Run the executable directly - no installation required!

### Option 2: Run from Source
1. Clone this repository
2. Install Python 3.8+
3. Install requirements: `pip install -r requirements.txt`
4. Run: `python inventory_app.py`

## Usage

### Basic Operations
1. **Create New Job**: Click "New Job" and enter a job name
2. **Add Items**: Click "Add Item" to add inventory items
3. **Take Photos**: Use the camera button to take photos of items
4. **Edit Items**: Double-click items in the list to edit details
5. **Categorize Items**: Mark items as cleaned, packed, stored, disposed, or repaired
6. **Set Costs**: Enter costs for cleaning, storage, packing, disposal, or repair
7. **Export**: Click "Export to Excel" to generate comprehensive reports

### Advanced Features
- **Multiple Images**: Add multiple photos per item using "Add Image" button
- **Item Notes**: Add detailed notes and descriptions for each item
- **Cost Defaults**: Set default costs that auto-populate for new items
- **Job Management**: Save, load, and switch between different jobs
- **Data Backup**: Export job data as JSON for backup or transfer

### Export Features
- Creates Excel file with multiple worksheets (Main Inventory, Disposal Items, Repair Items)
- Embeds thumbnail images directly in Excel cells
- Organizes full-size images in structured folders
- Generates cost summaries and totals
- Perfect for insurance claims and documentation

### Export File Structure
When you export a job, the following structure is created:
```
exports/
├── JobName_Images/
│   ├── Main_Inventory/
│   │   └── ItemName/
│   │       ├── image_001.jpg
│   │       └── image_002.jpg
│   ├── Disposal_Items/
│   │   └── ItemName/
│   │       └── image_001.png
│   └── Repair_Items/
│       └── ItemName/
│           └── image_001.jpg
└── JobName_Export.xlsx
```

### Project File Structure
```
inventory-management-system/
├── dist/                    # Built executable
│   └── InventoryManager.exe
├── images/                  # Original images (organized by job)
│   └── job_name/
│       └── image_files...
├── jobs/                    # Job data files
│   └── job_name.json
├── exports/                 # Excel exports and organized images
├── inventory_app.py         # Main application
├── export_job.py           # Export functionality
├── requirements.txt        # Python dependencies
├── build_exe.bat          # Build script
└── README.md              # This file
```

## Building from Source

To create your own executable:

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the build script:
   ```bash
   build_exe.bat
   ```

3. Find the executable in the `dist` folder

## Technical Details

- **GUI Framework**: Tkinter (built into Python)
- **Image Processing**: PIL (Pillow), OpenCV
- **Excel Generation**: openpyxl
- **Camera Integration**: OpenCV
- **Packaging**: PyInstaller

## Built with AI Assistance

This project was developed with assistance from GitHub Copilot AI to accelerate development and ensure code quality. The AI helped with:
- Code structure and best practices
- Error handling and debugging
- Documentation and comments
- Export functionality implementation
- User interface design patterns

Human oversight and testing ensured all functionality works as intended for real-world use cases.

## Troubleshooting

### Camera Issues
- Ensure camera permissions are granted
- Try different camera indices if camera doesn't work
- Check if other applications are using the camera
- Close other video apps (Teams, Zoom, etc.) before using camera

### Export Issues
- Ensure you have write permissions to the export folder
- Check that image files exist and are accessible
- Verify Excel file is not open in another application
- Try exporting to a different location if permissions fail

### Executable Issues
- If antivirus blocks the exe, add it to your antivirus exceptions
- Make sure you have .NET Framework installed (usually pre-installed on Windows)
- Try running as administrator if file access issues occur
- Check Windows Defender SmartScreen - click "More info" then "Run anyway"

### Performance Issues
- Close other applications if the app runs slowly
- Limit the number of images per item for better performance
- Use smaller image sizes if export takes too long

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is open source and available under the MIT License.

## Bugs

- Currently it has a few issues with moving items between lists in some scenarios. I plan to fox this soon. For now dont add items to the repairs or disposal sections.
- A few boxes dont sjow everything on screen when opening unless made fullscreen. I plan to rework the wondo scaling soon.
- When adding a image to an item the main window moves in front of the item widow requiring you to tab back over into it. Looking into this.

## Planned updates

- Auto assigned numbering for items.
- Adding multiple images at once.
- Adding a inbuilt quantity system to ewch item.

## Support

For issues and questions, please create an issue in the GitHub repository.

---

**Disclaimer**: This software is provided as-is for inventory management purposes. If it looks like AI made large parts of it, thats because it did. I needed this QUICKLY for a insurance claim and water was pouring out of the roof. It works and was thuroughly tested by me though.
