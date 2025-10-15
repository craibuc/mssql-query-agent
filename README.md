# Natural Language to SQL Query Agent

A Python application that converts natural language queries to SQL (using MSSQL syntax) and executes them against your database.

## Features

- **Natural Language Processing**: Convert plain English queries to SQL using Claude AI
- **MSSQL Syntax**: Generates Microsoft SQL Server compatible queries
- **Schema-Aware**: Automatically retrieves and uses your database schema for accurate query generation
- **Safe Execution**: Executes queries with proper error handling
- **Formatted Output**: Displays results in a clean, tabular format
- **Interactive CLI**: Easy-to-use command-line interface

## Prerequisites

- Python 3.8 or higher
- Microsoft SQL Server database
- ODBC Driver 17 for SQL Server (or compatible driver)
- Anthropic API key (for Claude AI)

## Installation

1. **Clone or download this repository**

2. **Install required packages:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install ODBC Driver (if not already installed):**

   - **Windows**: Download from [Microsoft's website](https://docs.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server)
   - **Linux**:
     ```bash
     # Ubuntu/Debian
     curl https://packages.microsoft.com/keys/microsoft.asc | apt-key add -
     curl https://packages.microsoft.com/config/ubuntu/$(lsb_release -rs)/prod.list > /etc/apt/sources.list.d/mssql-release.list
     apt-get update
     ACCEPT_EULA=Y apt-get install -y msodbcsql17
     ```
   - **macOS**:
     ```bash
     brew tap microsoft/mssql-release https://github.com/Microsoft/homebrew-mssql-release
     brew update
     brew install msodbcsql17
     ```

4. **Configure environment variables:**

   Copy `.env.example` to `.env` and fill in your details:
   ```bash
   cp .env.example .env
   ```

   Edit `.env`:
   ```env
   ANTHROPIC_API_KEY=your_anthropic_api_key

   DB_SERVER=your_server_name
   DB_DATABASE=your_database_name
   DB_USERNAME=your_username
   DB_PASSWORD=your_password
   DB_DRIVER=ODBC Driver 17 for SQL Server
   ```

   **Note**: For Windows Authentication, leave `DB_USERNAME` and `DB_PASSWORD` empty.

## Usage

### Interactive Mode

Run the application:
```bash
python query_agent.py
```

Then enter your queries in natural language:
```
Query> show me all customers from California

Query> what are the top 10 products by sales?

Query> count the number of orders in the last 30 days
```

Type `quit`, `exit`, or `q` to exit.

### Programmatic Usage

You can also use the QueryAgent class in your own Python code:

```python
from query_agent import QueryAgent

# Initialize the agent
agent = QueryAgent()

# Execute a natural language query
result = agent.query("show me all users registered in the last week")

if result['success']:
    print(f"SQL Query: {result['sql_query']}")
    print(f"Rows returned: {result['row_count']}")
    print(result['formatted_results'])
else:
    print(f"Error: {result['error']}")
```

## Example Queries

Here are some example natural language queries you can try:

- "Show me all customers"
- "List the top 5 products by price"
- "How many orders were placed last month?"
- "Find all employees in the Sales department"
- "What's the average order value?"
- "Show me customers who haven't ordered in the last 90 days"
- "List all products that are out of stock"

## How It Works

1. **Schema Retrieval**: The agent connects to your database and retrieves the complete schema (tables, columns, data types)

2. **Query Conversion**: Using Claude AI, the natural language query is converted to MSSQL syntax with full context of your database schema

3. **Query Execution**: The generated SQL query is executed against your database

4. **Result Formatting**: Results are formatted in a readable table format and displayed to the user

## Security Notes

- The application is designed to be read-only by default
- SQL injection protection through parameterized queries where applicable
- Always review generated SQL queries before using them in production
- Store your `.env` file securely and never commit it to version control
- Consider using a read-only database user for additional safety

## Troubleshooting

### Connection Issues

If you can't connect to the database:
- Verify your server name and credentials in `.env`
- Ensure the SQL Server is accessible from your machine
- Check if the ODBC driver is installed correctly
- For Azure SQL, use the full server name: `your-server.database.windows.net`

### Driver Issues

If you get driver-related errors:
- List available drivers: `pyodbc.drivers()`
- Update the `DB_DRIVER` in `.env` to match an available driver

### API Issues

If you get Anthropic API errors:
- Verify your API key is correct
- Check your API quota and billing status
- Ensure you have a stable internet connection

## Dependencies

- `anthropic`: For Claude AI integration
- `pyodbc`: For SQL Server connectivity
- `python-dotenv`: For environment variable management
- `tabulate`: For formatted table output

## License

MIT License - feel free to use and modify as needed.

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.