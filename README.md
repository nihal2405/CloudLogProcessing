# Log Processor Project

This project contains two Azure Functions designed to process large log files.
1. **Splitter Function**: Triggered when a file is uploaded to the `incoming` blob container. It splits the file into smaller chunks and saves them to the `chunks` container.
2. **Process Log File**: Triggered when a new chunk appears in the `chunks` container. It parses the log entries, identifies errors, and inserts them into an Azure SQL Database.

## Prerequisites

- [Python 3.8+](https://www.python.org/downloads/)
- [Azure CLI](https://docs.microsoft.com/en-us/cli/azure/install-azure-cli)
- [Azure Functions Core Tools](https://docs.microsoft.com/en-us/azure/azure-functions/functions-run-local)
- [ODBC Driver 17 for SQL Server](https://docs.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server) (required for pyodbc)

## Project Structure

```
LogProcessorProj/
├── process_log_file/       # Function: Reads chunks and inserts errors to SQL
│   ├── function.json
│   └── function_app.py
├── splitter_function/      # Function: Splits incoming files into chunks
│   ├── function.json
│   └── splitter_function.py
├── host.json
├── local.settings.json
└── requirements.txt
```

## Step-by-Step Azure Setup

Follow these commands to recreate the necessary Azure resources.

### 1. Login to Azure
```bash
az login
```

### 2. Set Variables
Modify these variables as needed for unique names.
```bash
RESOURCE_GROUP="LogProcessorRG"
LOCATION="eastus"
STORAGE_ACCOUNT="logprocstorage$RANDOM"
SQL_SERVER="logprocserver$RANDOM"
SQL_DB="LogDB"
ADMIN_USER=""
ADMIN_PASS=""  
```

### 3. Create Resource Group
```bash
az group create --name $RESOURCE_GROUP --location $LOCATION
```

### 4. Create Storage Account
```bash
az storage account create \
    --name $STORAGE_ACCOUNT \
    --resource-group $RESOURCE_GROUP \
    --location $LOCATION \
    --sku Standard_LRS
```

### 5. Create Blob Containers
Get the storage connection string first.
```bash
AZURE_STORAGE_CONNECTION_STRING=$(az storage account show-connection-string --name $STORAGE_ACCOUNT --resource-group $RESOURCE_GROUP --query connectionString --output tsv)

# Create 'incoming' container (input for splitter)
az storage container create --name incoming --connection-string $AZURE_STORAGE_CONNECTION_STRING

# Create 'chunks' container (output for splitter, input for processor)
az storage container create --name chunks --connection-string $AZURE_STORAGE_CONNECTION_STRING
```

### 6. Create Azure SQL Server and Database
```bash
# Create Server
az sql server create \
    --name $SQL_SERVER \
    --resource-group $RESOURCE_GROUP \
    --location $LOCATION \
    --admin-user $ADMIN_USER \
    --admin-password $ADMIN_PASS

# Create Database
az sql db create \
    --resource-group $RESOURCE_GROUP \
    --server $SQL_SERVER \
    --name $SQL_DB \
    --service-objective S0

# Allow Azure services to access the server
az sql server firewall-rule create \
    --resource-group $RESOURCE_GROUP \
    --server $SQL_SERVER \
    --name AllowAzureServices \
    --start-ip-address 0.0.0.0 \
    --end-ip-address 0.0.0.0

# Allow your local IP (optional, for local debugging)
MY_IP=$(curl -s http://whatismyip.akamai.com)
az sql server firewall-rule create \
    --resource-group $RESOURCE_GROUP \
    --server $SQL_SERVER \
    --name AllowMyIP \
    --start-ip-address $MY_IP \
    --end-ip-address $MY_IP
```

### 7. Initialize Database Schema
You need to create the `ErrorLogs` table. You can use `sqlcmd` or a tool like Azure Data Studio / SSMS.

Connection String format:
`Driver={ODBC Driver 17 for SQL Server};Server=tcp:<YOUR_SERVER>.database.windows.net,1433;Database=LogDB;Uid=<USER>;Pwd=<PASSWORD>;Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;`

**SQL Script:**
```sql
CREATE TABLE ErrorLogs (
    LogID VARCHAR(100) PRIMARY KEY,
    OriginalText NVARCHAR(MAX),
    Category VARCHAR(50),
    CreatedAt DATETIME DEFAULT GETDATE()
);
```

To run this via CLI (requires sqlcmd):
```bash
sqlcmd -S $SQL_SERVER.database.windows.net -U $ADMIN_USER -P $ADMIN_PASS -d $SQL_DB -Q "CREATE TABLE ErrorLogs (LogID VARCHAR(100) PRIMARY KEY, OriginalText NVARCHAR(MAX), Category VARCHAR(50), CreatedAt DATETIME DEFAULT GETDATE());"
```

## Configuration

Create a `local.settings.json` file in the root directory:

```json
{
  "IsEncrypted": false,
  "Values": {
    "AzureWebJobsStorage": "<YOUR_STORAGE_CONNECTION_STRING>",
    "FUNCTIONS_WORKER_RUNTIME": "python",
    "SQL_CONNECTION_STRING": "Driver={ODBC Driver 17 for SQL Server};Server=tcp:<YOUR_SERVER>.database.windows.net,1433;Database=LogDB;Uid=<USER>;Pwd=<PASSWORD>;Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;"
  }
}
```

## Running Locally

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Start the function app:
   ```bash
   func start
   ```

## Testing

Upload a log file to the `incoming` container to trigger the flow:

```bash
az storage blob upload \
    --container-name incoming \
    --file smalllog.txt \
    --name smalllog.txt \
    --connection-string $AZURE_STORAGE_CONNECTION_STRING
```

View the logs in your terminal where `func start` is running to see the processing. Verify data in SQL using Azure Portal or SQL tools.
