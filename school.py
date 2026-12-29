# cspell:ignore executemany Okafor Emeka Udo executescript

from typing import Annotated, Any

import sqlite3
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, TextContent, ToolAnnotations
from pydantic import BaseModel, Field

# Create tables
db = sqlite3.connect(':memory:', check_same_thread=False)
db.execute('PRAGMA foreign_keys = ON')
db.executescript('''
    CREATE TABLE students (
        id TEXT PRIMARY KEY,
        name TEXT,
        class TEXT,
        payment_id TEXT REFERENCES payments(id)
    );

    CREATE TABLE payments (
        id TEXT PRIMARY KEY,
        student_id TEXT REFERENCES students(id),
        amount INTEGER,
        status TEXT
    );
''')
db.executemany(
    'INSERT INTO students VALUES (?,?,?,?)',
    [
        ('1', 'Ada Okafor', 'Primary 3', None),
        ('2', 'Divine Emeka', 'Primary 6', None),
        ('3', 'Esther Udo', 'Nursery 2', None),
    ]
)
db.executemany(
    'INSERT INTO payments VALUES (?,?,?,?)',
    [
        ('1', '3', 120, 'paid'),
        ('2', '1', 100, 'owed'),
        ('3', '2', 80, 'paid'),
    ]
)
db.executemany(
    'UPDATE students SET payment_id = ? WHERE id = ?',
    [('2', '1'), ('3', '2'), ('1', '3')]
)