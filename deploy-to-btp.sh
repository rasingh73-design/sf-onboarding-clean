#!/bin/bash

# SAP BTP Cloud Foundry Deployment Script for sf-odata-uploader
# Region: us10

echo "================================================"
echo "SAP BTP Cloud Foundry Deployment Script"
echo "Application: sf-odata-uploader"
echo "Region: us10"
echo "================================================"
echo ""

# Set API endpoint
echo "Setting API endpoint to us10..."
cf api https://api.cf.us10.hana.ondemand.com

# Check if already logged in
if cf target &> /dev/null; then
    echo "Already logged in to Cloud Foundry"
else
    echo ""
    echo "Please login to Cloud Foundry..."
    echo "Get your temporary passcode from: https://login.cf.us10.hana.ondemand.com/passcode"
    cf login --sso
fi

# Show current target
echo ""
echo "Current target:"
cf target

# Navigate to application directory
cd "$(dirname "$0")"

# Deploy the application
echo ""
echo "Deploying application..."
cf push

# Show application status
echo ""
echo "Application deployed! Checking status..."
cf apps

echo ""
echo "================================================"
echo "Deployment complete!"
echo "================================================"
echo ""
echo "To view your application URL, run: cf apps"
echo "To view logs, run: cf logs sf-odata-uploader --recent"
echo ""