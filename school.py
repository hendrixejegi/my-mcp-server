# cspell:ignore executemany Okafor Emeka Udo executescript clsroom

from typing import Annotated, Any, Literal

import sqlite3
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, TextContent, ToolAnnotations
from pydantic import BaseModel, Field

# Data tools return
class Student(BaseModel):
    """One active student."""

    name:str = Field(description="The student's first and last name in the same order")
    clsroom:str = Field(description="The student's assigned classroom")

class Payment(BaseModel):
    """Payment information on a students fee."""

    name:str = Field(description="The student's name")
    amount:int = Field(description="The total amount paid or owed")
    status:Literal['paid', 'owes'] = Field(description="The status of the fee")

# Hints for host
SCHOOL_TOOL_ANNOTATIONS = ToolAnnotations(
    read_only_hint=True,
    destructive_hint=False,
    idempotent_hint=True,
    open_world_hint=False
)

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

# Helpers
def make_status_request(payment_id: Annotated[str, 'The unique identifier of the payment status requested']):
    query = '''
        SELECT
            payment.amount,
            payment.status,
            student.name
        FROM payments
        WHERE id = ?
        INNER JOIN students ON payments.student_id = students.id
    '''
    try:
        row = db.execute(
            query,
            (payment_id,)
        ).fetchone()
        return row
    except Exception as e:
        print(f'[REQUEST FAILED]: {e}')
        return None

def format_student(student: Student):
    return '\n'.join(
        [
            f"Name: {student.name}",
            f"Classroom: {student.clsroom}"
        ]
    )

def format_payment(payment: Payment):
    return f"{payment.name}'s {payment.status} {payment.amount}"

