# EventGrid
# README.md  
**Azure Blob → Event Grid → Function → Cosmos DB Auto-Indexer**  

### What This Project Does
When a file is uploaded to the `documents` container in Azure Blob Storage:  
→ Event Grid triggers an Azure Function (Python)  
→ Function reads the blob, extracts metadata + title + word count  
→ Indexes everything into Azure Cosmos DB (NoSQL)  
→ Safe for duplicates (uses `id = filename`)

### Features
- Works with `.txt`, `.md`, `.csv`, `.log`, `.json`, `.html`, etc.
- Extracts first `# H1` or first line as title
- Counts words in text files
- Upsert logic → re-uploading same file updates the record
- Partition key `/id` → optimal performance
- 100% serverless, no VMs

### Architecture
```
Blob Upload (documents container)
        ↓
   Event Grid (BlobCreated)
        ↓
Azure Function (Python - EventGridTrigger)
        ↓
Azure Cosmos DB (Documents container)
```

### Azure Resources Created
## Resource                  

| Resource Group           
| Storage Account          
| Cosmos DB Account        
| Database                 
| Container                 
| Function App (Python)     
| Function                  

### How to Run / Test (After Deployment)
1. Go to your Storage Account → Containers → `documents`
2. Upload any file (e.g., `notes.txt`, `report.md`, `data.csv`)
3. Wait 10–30 seconds
4. Open Cosmos DB → Data Explorer → `BlobIndexDB` → `Documents` → Items  
   → You will see a new document with full metadata!
## Run Locally
npm i -g azure-functions-core-tools@4 --unsafe-perm trueP func azurite func start

