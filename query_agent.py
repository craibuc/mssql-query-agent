"""
Natural Language to SQL Query Agent
Converts natural language queries to MSSQL syntax and executes them.
"""

import os
import sys
from typing import Dict, List, Optional, Tuple
from dotenv import load_dotenv
import pyodbc
from anthropic import Anthropic
from tabulate import tabulate


class QueryAgent:
    """Agent that converts natural language to SQL and executes queries."""

    def __init__(self):
        print("QueryAgent.__init__()")

        """Initialize the query agent with API and database connections."""
        load_dotenv()

        # Initialize Anthropic client
        api_key = os.getenv('ANTHROPIC_API_KEY')

        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment variables")

        self.client = Anthropic(api_key=api_key)

        # Database connection parameters
        self.db_config = {
            'server': os.getenv('DB_SERVER'),
            'database': os.getenv('DB_DATABASE'),
            'username': os.getenv('DB_USERNAME'),
            'password': os.getenv('DB_PASSWORD'),
            'driver': os.getenv('DB_DRIVER', 'FreeTDS'),
            'port': os.getenv('DB_PORT', '1433')
        }

        # Validate database configuration
        if not all([self.db_config['server'], self.db_config['database']]):
            raise ValueError("Database configuration incomplete. Check your .env file")

    def get_database_schema(self, connection: pyodbc.Connection) -> str:
        print("QueryAgent.get_database_schema()")

        """
        Retrieve database schema information to help with query generation.

        Args:
            connection: Active database connection

        Returns:
            String representation of the database schema
        """
        cursor = connection.cursor()

        schema_info = []

        # Get all tables
        cursor.execute("""
            SELECT  TABLE_SCHEMA,TABLE_NAME
            FROM    INFORMATION_SCHEMA.TABLES
            WHERE   1=1
            AND     TABLE_TYPE = 'BASE TABLE'
            AND     TABLE_NAME IN (
                       'PrivateHires','PrivateHireMovemnets','PrivateHireVehicles','PrivateHireDrivers',
                       'Clients','Drivers','Vehicles'
                    )
            ORDER BY TABLE_SCHEMA, TABLE_NAME
        """)

        tables = cursor.fetchall()

        for table in tables:
            schema_name = table.TABLE_SCHEMA
            table_name = table.TABLE_NAME

            schema_info.append(f"\nTable: {schema_name}.{table_name}")

            # Get columns for each table
            cursor.execute("""
                SELECT  COLUMN_NAME,DATA_TYPE,IS_NULLABLE,CHARACTER_MAXIMUM_LENGTH
                FROM    INFORMATION_SCHEMA.COLUMNS
                WHERE   TABLE_SCHEMA = ? AND TABLE_NAME = ?
                ORDER BY ORDINAL_POSITION
            """, schema_name, table_name)

            columns = cursor.fetchall()
            for col in columns:
                null_str = "NULL" if col.IS_NULLABLE == 'YES' else "NOT NULL"
                length_str = f"({col.CHARACTER_MAXIMUM_LENGTH})" if col.CHARACTER_MAXIMUM_LENGTH else ""
                schema_info.append(f"  - {col.COLUMN_NAME}: {col.DATA_TYPE}{length_str} {null_str}")

        # Save schema to local file for reference
        schema_path = os.path.join(os.getcwd(), "database_schema.txt")
        with open(schema_path, "w", encoding="utf-8") as f:
            f.write("\n".join(schema_info))

        return "\n".join(schema_info)

    def natural_language_to_sql(self, query: str, schema: str) -> str:
        print("QueryAgent.natural_language_to_sql()")

        """
        Convert natural language query to MSSQL syntax using Claude.

        Args:
            query: Natural language query from user
            schema: Database schema information

        Returns:
            SQL query string
        """
        prompt = f"""You are a SQL expert specializing in Microsoft SQL Server (MSSQL) syntax.

Database Schema:
{schema}

Convert the following natural language query to a valid MSSQL query.

Rules:
1. Use MSSQL syntax (e.g., TOP instead of LIMIT, GETDATE() for current date)
2. Return ONLY the SQL query, no explanations
3. Do not include markdown formatting or code blocks
4. Ensure the query is safe (read-only, no DROP, DELETE, TRUNCATE, or UPDATE unless explicitly requested)
5. Use proper table and column names from the schema provided

Natural Language Query: {query}

SQL Query:"""

        model = os.getenv('ANTHROPIC_MODEL')

        message = self.client.messages.create(
            model=model,
            max_tokens=1024,
            system=[
                {
                    "type": "text",
                    "text": "You are a SQL query expert.",
                },
                {
                    "type": "text",
                    "text": f"Database schema:\n{schema}",
                    "cache_control": {"type": "ephemeral"}  # Cache this!
                }
            ],
            messages=[{
                "role": "user",
                "content": prompt
            }]
        )

        # print("message", message)
        # Message(
        #     id='msg_011C5Kwh3rTLKJXTbmTn654D', 
        #     content=[
        #         TextBlock(citations=None, text='SELECT COUNT(*) AS ClientCount FROM dbo.Clients WHERE Deleted = 0 AND Suspend = 0', type='text')
        #     ], 
        #     model='claude-3-5-haiku-20241022', 
        #     role='assistant', 
        #     stop_reason='end_turn', 
        #     stop_sequence=None, 
        #     type='message', 
        #     usage=Usage(
        #         cache_creation=CacheCreation(
        #             ephemeral_1h_input_tokens=0, 
        #             ephemeral_5m_input_tokens=3838
        #         ), 
        #         cache_creation_input_tokens=3838, 
        #         cache_read_input_tokens=0, 
        #         input_tokens=3982, 
        #         output_tokens=29, 
        #         server_tool_use=None, 
        #         service_tier='standard'
        #     )
        # )

        print("message.usage.input_tokens", message.usage.input_tokens)
        print("message.usage.output_token", message.usage.output_tokens)

        sql_query = message.content[0].text.strip()

        # Remove markdown code blocks if present
        if sql_query.startswith('```'):
            lines = sql_query.split('\n')
            sql_query = '\n'.join(lines[1:-1]) if len(lines) > 2 else sql_query

        return sql_query.strip()

    def execute_query(self, sql_query: str) -> Tuple[List[str], List[tuple]]:
        print("QueryAgent.execute_query()")

        """
        Execute SQL query against the database.

        Args:
            sql_query: SQL query to execute

        Returns:
            Tuple of (column_names, rows)
        """
        # Create connection string
        conn_str = (
            f"DRIVER={{{self.db_config['driver']}}};"
            f"SERVER={self.db_config['server']};"
            f"PORT={self.db_config['port']};"
            f"DATABASE={self.db_config['database']};"
            f"TDS_Version=7.4;"
        )

        # Add authentication
        if self.db_config['username'] and self.db_config['password']:
            conn_str += f"UID={self.db_config['username']};PWD={self.db_config['password']}"
        else:
            conn_str += "Trusted_Connection=yes"

        # Execute query
        connection = pyodbc.connect(conn_str)
        cursor = connection.cursor()

        try:
            cursor.execute(sql_query)

            # Get column names
            columns = [column[0] for column in cursor.description] if cursor.description else []

            # Fetch all rows
            rows = cursor.fetchall()

            return columns, rows

        finally:
            cursor.close()
            connection.close()

    def format_results(self, columns: List[str], rows: List[tuple]) -> str:
        print("QueryAgent.format_results")

        """
        Format query results as a readable table.

        Args:
            columns: List of column names
            rows: List of result rows

        Returns:
            Formatted table string
        """
        if not rows:
            return "No results found."

        # Convert rows to list of lists for tabulate
        table_data = [list(row) for row in rows]

        return tabulate(table_data, headers=columns, tablefmt='grid')

    def query(self, natural_language_query: str) -> Dict:
        print("QueryAgent.query()")

        """
        Main method to process natural language query and return results.

        Args:
            natural_language_query: User's query in natural language

        Returns:
            Dictionary containing SQL query, results, and metadata
        """
        try:
            # Get database schema for context
            print("Connecting to database...")
            conn_str = (
                f"DRIVER={{{self.db_config['driver']}}};"
                f"SERVER={self.db_config['server']};"
                f"PORT={self.db_config['port']};"
                f"DATABASE={self.db_config['database']};"
                f"TDS_Version=7.4;"
            )

            if self.db_config['username'] and self.db_config['password']:
                conn_str += f"UID={self.db_config['username']};PWD={self.db_config['password']}"
            else:
                conn_str += "Trusted_Connection=yes"

            connection = pyodbc.connect(conn_str)

            print("Retrieving database schema...")
            schema = self.get_database_schema(connection)
            connection.close()

            # Convert natural language to SQL
            print("Converting query to SQL...")
            sql_query = self.natural_language_to_sql(natural_language_query, schema)

            # Execute query
            print("Executing query...")
            columns, rows = self.execute_query(sql_query)

            # Format results
            print("Formatting results...")
            formatted_results = self.format_results(columns, rows)

            return {
                'success': True,
                'natural_language_query': natural_language_query,
                'sql_query': sql_query,
                'columns': columns,
                'rows': rows,
                'formatted_results': formatted_results,
                'row_count': len(rows)
            }

        except Exception as e:
            return {
                'success': False,
                'natural_language_query': natural_language_query,
                'error': str(e),
                'error_type': type(e).__name__
            }


def main():
    """Main entry point for the CLI application."""
    print("=" * 70)
    print("Natural Language to SQL Query Agent")
    print("=" * 70)
    print()

    try:
        agent = QueryAgent()
    except Exception as e:
        print(f"Error initializing query agent: {e}")
        print("\nPlease ensure:")
        print("1. You have created a .env file with required configuration")
        print("2. All required packages are installed (pip install -r requirements.txt)")
        sys.exit(1)

    print("Agent initialized successfully!")
    print()
    print("Enter your query in natural language (or 'quit' to exit):")
    print("-" * 70)

    while True:
        try:
            user_query = input("\nQuery> ").strip()

            if not user_query:
                continue

            if user_query.lower() in ['quit', 'exit', 'q']:
                print("\nGoodbye!")
                break

            print()
            result = agent.query(user_query)

            if result['success']:
                print(f"Generated SQL Query:")
                print("-" * 70)
                print(result['sql_query'])
                print("-" * 70)
                print()
                print(f"Results ({result['row_count']} rows):")
                print(result['formatted_results'])
            else:
                print(f"Error: {result['error']}")
                print(f"Error Type: {result['error_type']}")

        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"\nUnexpected error: {e}")


if __name__ == "__main__":
    main()
