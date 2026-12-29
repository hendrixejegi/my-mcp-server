# cspell:ignore executemany Okafor Emeka Udo executescript clsroom

from typing import Annotated, Literal

import sqlite3
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, TextContent, ToolAnnotations
from pydantic import BaseModel, Field

# Data tools return
class Student(BaseModel):
    """One active student."""

    name:str = Field(description="The student's first and last name in the same order")
    cls_room:str = Field(description="The student's assigned classroom")

class Payment(BaseModel):
    """Payment information on a students fee."""

    name:str = Field(description="The student's name")
    amount:int = Field(description="The total amount paid or owed")
    status:Literal['paid', 'owes'] = Field(description="The status of the fee")

class SearchResult(Student):
    "Student search result"

    payment_id:str = Field(description="The student's payment ID")

class SearchResults(BaseModel):
    """Student search results."""

    results: list[SearchResult] = Field(description="Matching students, empty if there are none")

# Hints for host
SCHOOL_TOOL_ANNOTATIONS = ToolAnnotations(
    read_only_hint=True,
    destructive_hint=False,
    idempotent_hint=True,
    open_world_hint=False
)

# Initialize MCP server
mcp = MCPServer("school", version="1.0.0", subscriptions=False)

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
def make_status_request(payment_id: str):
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
            f"Classroom: {student.cls_room}"
        ]
    )

def format_payment(payment: Payment):
    return f"{payment.name}'s {payment.status} {payment.amount}"

def format_search_result(results: list[SearchResult]):
    return '\n\n'.join(
        [
            (
                '\n'.join(
                    [
                        f"Name: {r.name}",
                        f"Class: {r.cls_room}",
                        f"Payment ID: {r.payment_id}"
                    ]
                )
            )
            for r in results
        ]
    )

# Tools
@mcp.tool(title="School: Get Student", annotations=SCHOOL_TOOL_ANNOTATIONS)
def school_get_student(student_id: Annotated[str, 'The unique identifier of the student to retrieve']) -> Annotated[CallToolResult, Student]:
    """
    Retrieves a student's information from the school database.
    Accepts a student ID and returns the student's name and current class.
    If no student matches the supplied ID, it returns an error explaining
    which IDs are available and how to proceed.
    """

    row = db.execute(
        'SELECT name, class FROM students WHERE id = ?',
        (student_id,)
    ).fetchone()

    if not row:
        raise ToolError(
            f"No student found with ID {student_id}. "
            "Valid student IDs are 1, 2, and 3. "
            "Try one of these IDs or use school_search_students to find a student."
        )

    student = Student(
        name = row[0],
        cls_room=row[1]
    )
    return CallToolResult(
        content=[TextContent(type='text', text=format_student(student))],
        structured_content=student.model_dump(mode='json')
    )

@mcp.tool(title="School: Check Payment Status", annotations=SCHOOL_TOOL_ANNOTATIONS)
def school_check_payment_status(payment_id: Annotated[str, 'The unique identifier of the payment to check']) -> Annotated[CallToolResult, Payment]:
    """
    Checks the status of a payment through the school's payment API.
    Accepts a payment ID and returns the associated student's name and payment's status.
    If no payment matches the supplied ID, it returns an error explaining
    the issue and suggesting the next step.
    """

    row = make_status_request(payment_id)
    if not row:
        raise ToolError(
            f"No payment found with ID {payment_id}. "
            "Verify the payment ID or search for the student using "
            "school_search_students and to get payment ID."
        )
    payment = Payment(
        amount=row[0],
        status=row[1],
        name=row[2]
    )
    return CallToolResult(
        content=[TextContent(type='text', text=format_payment(payment))],
        structured_content=payment.model_dump(mode='json')
    )

@mcp.tool(title="School: Search Students", annotations=SCHOOL_TOOL_ANNOTATIONS)
def school_search_students(
    query: Annotated[str, Field(description="The student's full or partial name, or unique student ID to search for.")],
    limit: Annotated[int, Field(ge=1, le=10, description='Maximum matches to return')] =5
) -> Annotated[CallToolResult, SearchResults]:
    """
    Searches the school's student records using a student's name or unique student ID.

    Use this tool when you need to find a student but do not have enough
    information to retrieve their record directly. It supports full or
    partial name searches and exact student ID searches.

    This tool only searches student records; it does not create, update,
    delete, or modify student information. If no matching student is found,
    it returns an error with guidance on how to refine the search query.
    """

    query = '''
        SELECT
            name,
            class,
            payment_id
        FROM students
        WHERE
            name LIKE ? OR id = ?
        LIMIT ?
    '''

    rows = db.execute(
        query,
        ('%' + query + '%', query, limit)
    ).fetchall()

    if not rows:
        raise ToolError(
            'No orders match ' + repr(query) + '. Try part of the customer name, or an id like ORD-1001.'
        )

    result = SearchResults(
        results=[
            SearchResult(
                name=row[0],
                cls_room=row[1],
                payment_id=row[2]
            )
            for row in rows
        ]
    )

    return CallToolResult(
        content=[TextContent(type='text', text=format_search_result(result.results))],
        structured_content=result.model_dump(mode='json')
    )