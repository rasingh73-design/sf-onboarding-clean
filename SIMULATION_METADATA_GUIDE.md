# Simulation Mode & Metadata Features Guide

## 🎯 Overview

The application now includes two powerful new features:
1. **Simulation Mode**: Test your uploads without making actual changes
2. **Metadata Integration**: Automatic entity key detection for proper upsert operations

## 🧪 Simulation Mode

### What is it?
Simulation mode allows you to test your Excel file and see exactly what OData API calls would be made **without actually performing any updates** to your SuccessFactors system.

### How to use it:
1. Check the **"Simulation Mode"** checkbox before uploading
2. Upload your Excel file as normal
3. The application will process all worksheets and generate the OData URLs
4. Review the generated URLs in the "Simulation Results" section
5. Download the URLs as JSON for documentation or review

### Benefits:
- ✅ **Zero Risk**: No changes made to your SF system
- ✅ **Validation**: Verify URLs are correctly constructed
- ✅ **Documentation**: Generate a list of all API calls for audit trails
- ✅ **Testing**: Test with production data without consequences
- ✅ **Training**: Learn how the application constructs OData calls

### What you'll see:
```json
[
  {
    "record_index": 1,
    "url": "https://api.successfactors.com/odata/v2/FOCompany(externalCode='KW01')",
    "method": "POST/PUT",
    "keys": ["externalCode"]
  }
]
```

## 🔑 Metadata Integration

### What is it?
The application can now extract entity keys from OData metadata to construct proper upsert URLs. Entity keys are the unique identifiers for each entity type (e.g., `externalCode` for FOCompany, `userId` for User).

### Two Metadata Sources:

#### 1. Local Resources Folder (Default)
- **File**: `resources/metadata.xml`
- **Pros**: Faster, works offline, no additional API calls
- **Cons**: Must be updated if SF metadata changes
- **Use when**: You have a current metadata file and want faster processing

#### 2. Fetch from Target System
- **Source**: `{base_url}/odata/v2/$metadata`
- **Pros**: Always current, automatically adapts to system changes
- **Cons**: Slower, requires additional API call per processing session
- **Use when**: You want the most current metadata or local file is outdated

### How to use it:

1. **Using Local Metadata** (Default):
   - Ensure `resources/metadata.xml` exists
   - Select "Local Resources Folder" in the dropdown
   - Process normally

2. **Fetching from Target System**:
   - Select "Fetch from Target System" in the dropdown
   - The application will fetch metadata at the start of processing
   - Metadata is cached for the session

### What are Entity Keys?

Entity keys are the fields that uniquely identify a record. For example:

| Entity | Keys |
|--------|------|
| FOCompany | externalCode, effectiveStartDate |
| User | userId |
| PerPerson | personIdExternal |
| FOLocation | externalCode, effectiveStartDate |

### How it improves upserts:

**Without Keys**:
```
POST https://api.successfactors.com/odata/v2/FOCompany
```

**With Keys**:
```
POST https://api.successfactors.com/odata/v2/FOCompany
(if fails, tries)
PUT https://api.successfactors.com/odata/v2/FOCompany(externalCode='KW01',effectiveStartDate=datetime'1900-01-01T00:00:00')
```

The second approach properly handles both create and update scenarios!

## 📋 Updating Local Metadata

If you need to update the local metadata file:

1. **Fetch from SuccessFactors**:
   ```bash
   curl -u "username:password" \
     "https://api.successfactors.com/odata/v2/$metadata" \
     > resources/metadata.xml
   ```

2. **Or use the application**:
   - Run once with "Fetch from Target System"
   - Copy the metadata from logs if needed
   - Save to `resources/metadata.xml`

## 🔄 Typical Workflows

### Workflow 1: Safe Testing
1. ☑️ Check "Simulation Mode"
2. Select "Local Resources Folder"
3. Upload Excel file
4. Review generated URLs
5. Verify correctness
6. Re-run without simulation mode

### Workflow 2: First-Time Setup
1. Select "Fetch from Target System"
2. ☑️ Check "Simulation Mode"
3. Upload a small test file
4. Verify URLs are constructed correctly
5. Save metadata for future use
6. Re-run with real data

### Workflow 3: Production Run
1. Ensure `resources/metadata.xml` is current
2. Select "Local Resources Folder"
3. Leave "Simulation Mode" unchecked
4. Upload your production file
5. Monitor progress

## 🎓 Example Use Cases

### Use Case 1: Training
**Scenario**: Training a new team member
- Use simulation mode with sample data
- Show them the generated URLs
- Explain how each endpoint is constructed
- No risk to production data

### Use Case 2: Validation
**Scenario**: Validating a complex Excel file before production
- Run in simulation mode first
- Review all generated URLs
- Check for any anomalies
- Fix issues before real run

### Use Case 3: Documentation
**Scenario**: Creating documentation for audit
- Run simulation mode
- Download URLs as JSON
- Include in your documentation
- Proof of what changes were attempted

### Use Case 4: Troubleshooting
**Scenario**: An upsert is failing
- Check if metadata is current
- Run in simulation to see exact URLs
- Compare with working examples
- Identify the issue

## ⚠️ Important Notes

1. **Simulation Mode Performance**: Simulation is much faster as it doesn't make actual API calls
2. **Metadata Caching**: Remote metadata is cached per session, not persisted
3. **Key Availability**: Not all entities may have keys in metadata
4. **Backwards Compatibility**: If no keys found, falls back to POST-only mode
5. **Error Handling**: Simulation mode doesn't catch authentication errors

## 🔍 Technical Details

### Metadata Parsing
The application parses the OData `$metadata` XML to extract `EntityType` definitions and their `Key` elements:

```xml
<EntityType Name="FOCompany">
  <Key>
    <PropertyRef Name="externalCode"/>
    <PropertyRef Name="effectiveStartDate"/>
  </Key>
  ...
</EntityType>
```

### URL Construction
With keys `['externalCode', 'effectiveStartDate']` and record data:
```python
{
  "externalCode": "KW01",
  "effectiveStartDate": "1900-01-01T00:00:00",
  "name": "Kuwait Company"
}
```

Generated URL:
```
FOCompany(externalCode='KW01',effectiveStartDate=datetime'1900-01-01T00:00:00')
```

## 📊 Monitoring

### Simulation Mode Indicators
- Status badge shows "SIMULATION" instead of "PROCESSING"
- Completed items show "simulated" status
- URLs displayed in dedicated section
- Download button appears for URL export

### Progress Tracking
Both modes show:
- Total endpoints
- Completed count
- Real-time progress bar
- Current endpoint being processed

## 🤔 FAQ

**Q: Can I run simulation mode on production data?**
A: Yes! That's one of its main benefits - test with real data, zero risk.

**Q: How often should I update local metadata?**
A: After any major SF system changes or quarterly as a best practice.

**Q: What if metadata fetch fails?**
A: The application falls back to POST-only mode and logs a warning.

**Q: Can I save simulation URLs for later?**
A: Yes! Use the "Download URLs as JSON" button.

**Q: Do I need metadata for simulation mode?**
A: No, but it will generate more accurate URLs with proper keys.

## 💡 Best Practices

1. ✅ Always run simulation mode with new Excel files first
2. ✅ Keep local metadata updated for faster processing
3. ✅ Download simulation URLs for documentation
4. ✅ Use remote metadata when setting up initially
5. ✅ Test with a small file before full production run
6. ✅ Review simulation results before actual upserts

## 🚀 Next Steps

After mastering these features:
1. Set up automated testing with simulation mode
2. Create standard operating procedures
3. Document your specific entity keys
4. Build confidence with risk-free testing

---

For more information, see the main [README.md](README.md) and [DEPLOYMENT.md](DEPLOYMENT.md).