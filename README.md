# 🚀 SAP SuccessFactors OData Uploader

[![Python Version](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Flask](https://img.shields.io/badge/Flask-3.0.0-green.svg)](https://flask.palletsprojects.com/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![SAP BTP](https://img.shields.io/badge/SAP%20BTP-Ready-orange.svg)](https://www.sap.com/products/business-technology-platform.html)

A powerful Flask-based web application for uploading Excel files and upserting data to SAP SuccessFactors via OData API with real-time progress tracking and comprehensive error handling.

## ✨ Features

- 🎯 **Destination Management**: Select from multiple SF destinations defined in inventory.txt
- 📊 **Excel Upload**: Upload Excel files with multiple worksheets (.xlsx, .xls)
- 🔄 **Sequential Processing**: Process worksheets in order based on CSV configuration
- 📈 **Real-time Progress Tracking**: Live updates with visual progress bar
- 🛡️ **Comprehensive Error Handling**: Detailed error logging with OData response details
- ⏸️ **Endpoint Stopper**: Stop processing after a specific endpoint
- 🔄 **Auto-restart Capability**: Resume from where processing stopped
- ☁️ **SAP BTP Ready**: Pre-configured for Cloud Foundry deployment
- 📝 **Detailed Logging**: Timestamp-based log files for audit trails
- 🎨 **Beautiful UI**: Modern, responsive interface with gradient design

## 📸 Screenshots

![Main Interface](docs/screenshot-main.png)
*Main upload interface with destination selector*

![Progress Tracking](docs/screenshot-progress.png)
*Real-time progress tracking with endpoint details*

## 🏗️ Architecture

```
sf-odata-uploader/
├── app.py                      # Main Flask application
├── manifest.yml                # SAP BTP deployment config
├── requirements.txt            # Python dependencies
├── Procfile                    # Process configuration
├── runtime.txt                 # Python version spec
├── README.md                   # This file
├── DEPLOYMENT.md               # Deployment guide
├── .gitignore                  # Git ignore rules
├── resources/                  # Configuration files
│   ├── inventory.txt          # SF destinations (tab-separated)
│   └── sf-endpoints.csv       # Endpoint configurations
├── templates/                  # HTML templates
│   └── index.html             # Main UI
├── uploads/                    # Uploaded Excel files (auto-created)
└── logs/                       # Application logs (auto-created)
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11 or higher
- pip (Python package manager)
- Git
- Cloud Foundry CLI (for BTP deployment)

### Local Development

1. **Clone the repository**:
   ```bash
   git clone https://github.com/YOUR_USERNAME/sf-odata-uploader.git
   cd sf-odata-uploader
   ```

2. **Create virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure resources**:
   - Update `resources/inventory.txt` with your SF destinations
   - Update `resources/sf-endpoints.csv` if needed

5. **Run the application**:
   ```bash
   python app.py
   ```

6. **Open in browser**:
   ```
   http://localhost:5000
   ```

## ☁️ SAP BTP Deployment

### Quick Deploy

```bash
cf login -a <YOUR_API_ENDPOINT>
cd sf-odata-uploader
cf push
```

### Detailed Instructions

See [DEPLOYMENT.md](DEPLOYMENT.md) for comprehensive deployment guide including:
- Prerequisites
- Step-by-step deployment
- Post-deployment configuration
- Monitoring and troubleshooting
- Security best practices

## 📋 Configuration Files

### `resources/inventory.txt`
Tab-separated file containing SF destination details:

```
SF_COMPANY	SF_BASE_URL	SF_USERNAME	SF_PASSWORD
COMPANY1	https://api.successfactors.com	user@company1	password1
COMPANY2	https://api.successfactors.eu	user@company2	password2
```

### `resources/sf-endpoints.csv`
CSV file defining worksheet-to-endpoint mappings:

```csv
Description,Function Name,Parameters,EndPoints
LegalEntity,Import Generic Object (CSV),LegalEntity,FOCompany
Location,Import Foundation Objects,HrisElementTypeEnum.LOCATION,FOLocation
BasicInfo,Import Basic Employee Information,(Blank),User
```

**Key Fields**:
- **Description**: Worksheet name in the Excel file
- **EndPoints**: OData endpoint name for API calls

## 🎯 Usage

1. **Select Destination**: Choose your SF system from the dropdown
2. **Select Stop Point** (Optional): Choose where to stop processing
3. **Upload Excel File**: Select your data file (e.g., PCM_KWT_V3.xlsx)
4. **Start Processing**: Click the upload button
5. **Monitor Progress**: Watch real-time updates for each endpoint

## 📊 Progress Tracking

The application provides comprehensive progress information:

- ✅ **Total Endpoints**: Number of endpoints to process
- ✅ **Completed**: Successfully processed endpoints
- ❌ **Failed**: Failed endpoints with detailed error messages
- 🔄 **Current Status**: Real-time status of current operation
- 📊 **Progress Bar**: Visual representation of overall progress
- 🎨 **Color-coded Status**: Easy identification of endpoint status

## 🛡️ Error Handling

When errors occur:
- ⏹️ Processing stops immediately
- 📝 Detailed error logging including:
  - OData URL attempted
  - HTTP status code
  - API response error message
  - Record index that failed
- 🖥️ Errors displayed in UI with expandable details
- 📄 Full traceback in log files

## 🔄 Restart Capability

If processing stops due to an error:
1. Review error details in the UI or log files
2. Fix any data issues in the Excel file
3. Use "Stop After Endpoint" dropdown to select last successful endpoint
4. Re-upload and process - it will start from the next endpoint

## 🔐 Security Features

- 🔒 Secure file upload with validation
- 🗂️ Credentials stored in resources folder (not in code)
- 🔑 Session management
- 🌍 Environment variable support for production
- 📝 Comprehensive logging for audit trails
- 🚫 .gitignore configured to exclude sensitive files

## 🧪 Testing

### Test Locally

```bash
# Run the application
python app.py

# In another terminal, test the health endpoint
curl http://localhost:5000/health

# Upload a test file through the web interface
```

### Run Tests (if implemented)

```bash
pytest tests/
```

## 📈 Monitoring

### Health Check

```bash
curl https://your-app-url.cfapps.io/health
```

### View Logs

```bash
# Cloud Foundry
cf logs sf-odata-uploader --recent

# Local
tail -f logs/app_*.log
```

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Troubleshooting

### Common Issues

**Issue**: "No file uploaded" error
- **Solution**: Ensure you've selected a file before clicking submit

**Issue**: "Invalid file type" error
- **Solution**: Only .xlsx and .xls files are supported

**Issue**: OData authentication errors
- **Solution**: Verify credentials in inventory.txt and check user permissions

**Issue**: Worksheet not found errors
- **Solution**: Ensure worksheet names match the "Description" column in CSV exactly

**Issue**: Memory issues
- **Solution**: Increase memory in manifest.yml or split large files

For more troubleshooting tips, see [DEPLOYMENT.md](DEPLOYMENT.md#troubleshooting).

## 📚 Documentation

- [DEPLOYMENT.md](DEPLOYMENT.md) - Comprehensive deployment guide
- [API Documentation](#api-endpoints) - REST API endpoints
- [SuccessFactors OData API Guide](https://help.sap.com/docs/SAP_SUCCESSFACTORS_PLATFORM/d599f15995d348a1b45ba5603e2aba9b/03e1fc3791684367a6a76a614a2916de.html)

## 🌟 Features Roadmap

- [ ] Multi-file upload support
- [ ] Scheduled uploads
- [ ] Email notifications on completion
- [ ] Data validation before upload
- [ ] Rollback functionality
- [ ] Advanced filtering options
- [ ] Export progress reports
- [ ] API key authentication

## 👥 Support

For issues or questions:
- 📧 Email: your-email@example.com
- 🐛 GitHub Issues: [Create an issue](https://github.com/YOUR_USERNAME/sf-odata-uploader/issues)
- 📖 Documentation: [Wiki](https://github.com/YOUR_USERNAME/sf-odata-uploader/wiki)

## 🙏 Acknowledgments

- Flask framework and community
- SAP SuccessFactors documentation
- pandas library for Excel processing
- All contributors and users

---

Made with ❤️ for SAP SuccessFactors users

[![GitHub stars](https://img.shields.io/github/stars/YOUR_USERNAME/sf-odata-uploader?style=social)](https://github.com/YOUR_USERNAME/sf-odata-uploader/stargazers)
[![GitHub forks](https://img.shields.io/github/forks/YOUR_USERNAME/sf-odata-uploader?style=social)](https://github.com/YOUR_USERNAME/sf-odata-uploader/network/members)