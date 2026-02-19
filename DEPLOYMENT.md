# Deployment Guide - SAP SuccessFactors OData Uploader

## Prerequisites

- Cloud Foundry CLI installed
- Access to SAP BTP Cloud Foundry environment
- Python 3.11+ for local testing
- Git (optional, for version control)

## Pre-Deployment Checklist

- [ ] Update `resources/inventory.txt` with your SF destinations
- [ ] Verify `resources/sf-endpoints.csv` matches your requirements
- [ ] Test locally before deploying
- [ ] Change SECRET_KEY in manifest.yml to a secure random value
- [ ] Review memory allocation in manifest.yml (default: 512M)

## Local Testing

1. **Create Virtual Environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run Application**:
   ```bash
   python app.py
   ```

4. **Test**:
   - Open http://localhost:5000
   - Upload a test Excel file
   - Monitor the progress

## SAP BTP Deployment

### Step 1: Login to Cloud Foundry

```bash
cf login -a <YOUR_API_ENDPOINT>
```

Example endpoints:
- US East: `https://api.cf.us10.hana.ondemand.com`
- EU: `https://api.cf.eu10.hana.ondemand.com`
- Asia Pacific: `https://api.cf.ap11.hana.ondemand.com`

### Step 2: Target Organization and Space

```bash
cf target -o <YOUR_ORG> -s <YOUR_SPACE>
```

### Step 3: Deploy Application

```bash
cd sf-odata-uploader
cf push
```

The application will be deployed with:
- Random route (URL will be generated)
- 512MB memory
- 1 instance
- Python buildpack

### Step 4: Verify Deployment

```bash
cf apps
```

Find your app's URL and open it in a browser.

### Step 5: View Logs (if needed)

```bash
cf logs sf-odata-uploader --recent
```

Or for real-time logs:
```bash
cf logs sf-odata-uploader
```

## Post-Deployment Configuration

### Set Environment Variables

For production, set a secure SECRET_KEY:

```bash
cf set-env sf-odata-uploader SECRET_KEY "your-very-secure-random-key-here"
cf restage sf-odata-uploader
```

### Increase Memory (if needed)

If processing large files:

```bash
cf scale sf-odata-uploader -m 1G
```

### Add Multiple Instances (for high availability)

```bash
cf scale sf-odata-uploader -i 2
```

## Custom Domain (Optional)

If you want a custom URL:

1. **Map Route**:
   ```bash
   cf map-route sf-odata-uploader <YOUR_DOMAIN> --hostname sf-uploader
   ```

2. **Update manifest.yml**:
   ```yaml
   applications:
   - name: sf-odata-uploader
     routes:
       - route: sf-uploader.<YOUR_DOMAIN>
   ```

3. **Re-push**:
   ```bash
   cf push
   ```

## Updating the Application

1. **Make Changes** to your code

2. **Test Locally**

3. **Re-deploy**:
   ```bash
   cf push
   ```

## Monitoring

### Check Application Status

```bash
cf app sf-odata-uploader
```

### View Recent Logs

```bash
cf logs sf-odata-uploader --recent
```

### Check Application Health

```bash
curl https://<YOUR_APP_URL>/health
```

## Backup and Restore

### Backup Configuration Files

Regularly backup:
- `resources/inventory.txt`
- `resources/sf-endpoints.csv`

### Export Environment Variables

```bash
cf env sf-odata-uploader > env-backup.txt
```

## Security Best Practices

1. **Rotate Credentials**:
   - Regularly update passwords in inventory.txt
   - Re-deploy after updating credentials

2. **Restrict Access**:
   - Consider adding authentication middleware
   - Use SAP BTP's authentication services

3. **Monitor Usage**:
   - Review logs regularly
   - Set up alerts for errors

4. **Secure Storage**:
   - Don't commit inventory.txt to version control
   - Use environment variables for sensitive data

## Troubleshooting

### Application Won't Start

1. Check logs:
   ```bash
   cf logs sf-odata-uploader --recent
   ```

2. Verify buildpack:
   ```bash
   cf app sf-odata-uploader
   ```

3. Check memory allocation:
   ```bash
   cf scale sf-odata-uploader -m 768M
   ```

### Out of Memory Errors

Increase memory allocation:
```bash
cf scale sf-odata-uploader -m 1G
cf restage sf-odata-uploader
```

### Slow Performance

1. **Increase Instances**:
   ```bash
   cf scale sf-odata-uploader -i 2
   ```

2. **Optimize Batch Size**:
   - Modify the upsert function in app.py
   - Process records in smaller batches

### Connection Timeouts

Increase timeout in manifest.yml:
```yaml
timeout: 300
```

Then re-push:
```bash
cf push
```

## Rollback

If deployment fails, rollback to previous version:

```bash
cf push sf-odata-uploader --strategy rolling
```

Or restore from backup:
```bash
cf rollback sf-odata-uploader
```

## Maintenance Window

For updates requiring downtime:

1. **Notify Users**
2. **Stop Application**:
   ```bash
   cf stop sf-odata-uploader
   ```
3. **Deploy Updates**:
   ```bash
   cf push
   ```
4. **Verify**
5. **Start Application** (if not auto-started):
   ```bash
   cf start sf-odata-uploader
   ```

## Production Checklist

Before going to production:

- [ ] Changed SECRET_KEY to secure random value
- [ ] Tested with production-like data volumes
- [ ] Configured proper memory allocation
- [ ] Set up monitoring and alerting
- [ ] Documented access procedures
- [ ] Backed up configuration files
- [ ] Verified SF credentials have appropriate permissions
- [ ] Tested error handling with invalid data
- [ ] Reviewed and optimized timeout settings
- [ ] Set up log rotation/archival

## Support Contacts

- **Technical Issues**: [Your IT Support]
- **SF API Issues**: [SF Support]
- **BTP Issues**: [BTP Support]

## Additional Resources

- [Cloud Foundry CLI Documentation](https://docs.cloudfoundry.org/cf-cli/)
- [SAP BTP Documentation](https://help.sap.com/docs/BTP)
- [Flask Documentation](https://flask.palletsprojects.com/)
- [SuccessFactors OData API Guide](https://help.sap.com/docs/SAP_SUCCESSFACTORS_PLATFORM/d599f15995d348a1b45ba5603e2aba9b/03e1fc3791684367a6a76a614a2916de.html)