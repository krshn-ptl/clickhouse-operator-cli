"""Complete schema data models with Pydantic validation."""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator


class Column(BaseModel):
    """Column definition."""
    name: str
    type: str
    default: Optional[str] = None
    materialized: Optional[str] = None
    alias: Optional[str] = None
    codec: Optional[str] = None
    comment: Optional[str] = None


class Index(BaseModel):
    """Index definition."""
    name: str
    columns: str  # Column expression
    type: str  # bloom_filter, set, minmax, etc.
    granularity: int = 1
    params: Optional[Dict[str, Any]] = None


class TTLRule(BaseModel):
    """TTL rule definition."""
    expression: str
    action: str  # DELETE, TO VOLUME, etc.
    volume: Optional[str] = None


class Engine(BaseModel):
    """Engine definition (per-table)."""
    type: str  # ReplicatedMergeTree, SummingMergeTree, etc.
    params: List[str] = Field(default_factory=list)  # Engine-specific parameters


class Table(BaseModel):
    """Table definition."""
    database: str
    name: str
    columns: List[Column] = Field(default_factory=list)
    indexes: List[Index] = Field(default_factory=list)
    engine: Engine
    partition_by: Optional[str] = None
    order_by: Optional[str] = None
    primary_key: Optional[str] = None
    sample_key: Optional[str] = None
    ttl: List[TTLRule] = Field(default_factory=list)
    settings: Dict[str, Any] = Field(default_factory=dict)
    on_cluster: Optional[str] = None
    
    @property
    def full_name(self) -> str:
        """Get full table name (database.table)."""
        return f"{self.database}.{self.name}"


class MaterializedView(BaseModel):
    """Materialized view definition."""
    database: str
    name: str
    target_table: str  # TO clause
    query: str  # SELECT statement
    on_cluster: Optional[str] = None
    
    @property
    def full_name(self) -> str:
        """Get full view name."""
        return f"{self.database}.{self.name}"


class View(BaseModel):
    """View definition."""
    database: str
    name: str
    query: str  # SELECT statement
    on_cluster: Optional[str] = None
    
    @property
    def full_name(self) -> str:
        """Get full view name."""
        return f"{self.database}.{self.name}"


class Database(BaseModel):
    """Database definition."""
    name: str
    on_cluster: Optional[str] = None
    settings: Dict[str, Any] = Field(default_factory=dict)


class User(BaseModel):
    """User definition."""
    name: str
    auth_method: str = "sha256_password"
    password_template: str  # {{PASSWORD}} template
    profile: Optional[str] = None
    quota: Optional[str] = None
    on_cluster: Optional[str] = None
    settings: Dict[str, Any] = Field(default_factory=dict)


class Role(BaseModel):
    """Role definition."""
    name: str
    settings: Dict[str, Any] = Field(default_factory=dict)
    on_cluster: Optional[str] = None


class Grant(BaseModel):
    """Grant definition."""
    privileges: List[str]
    object: str  # database.table, database.*, *.*
    user: str
    on_cluster: Optional[str] = None


class Schema(BaseModel):
    """Complete schema with all object types."""
    databases: List[Database] = Field(default_factory=list)
    tables: List[Table] = Field(default_factory=list)
    materialized_views: List[MaterializedView] = Field(default_factory=list)
    views: List[View] = Field(default_factory=list)
    users: List[User] = Field(default_factory=list)
    roles: List[Role] = Field(default_factory=list)
    grants: List[Grant] = Field(default_factory=list)
    
    def get_table(self, database: str, name: str) -> Optional[Table]:
        """Get table by database and name."""
        for table in self.tables:
            if table.database == database and table.name == name:
                return table
        return None
    
    def get_database(self, name: str) -> Optional[Database]:
        """Get database by name."""
        for db in self.databases:
            if db.name == name:
                return db
        return None
    
    def get_user(self, name: str) -> Optional[User]:
        """Get user by name."""
        for user in self.users:
            if user.name == name:
                return user
        return None

