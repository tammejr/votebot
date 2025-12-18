"""
Database module for vote bot
"""
import psycopg
from psycopg_pool import AsyncConnectionPool
import os
from typing import List, Dict, Optional
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


class Database:
    def __init__(self):
        self.pool: Optional[AsyncConnectionPool] = None

    async def connect(self):
        """Create database connection pool"""
        self.pool = AsyncConnectionPool(DATABASE_URL, min_size=1, max_size=10, open=False)
        await self.pool.open()
        await self.pool.wait()

    async def close(self):
        """Close database connection pool"""
        if self.pool:
            await self.pool.close()

    async def init_db(self):
        """Initialize database tables"""
        async with self.pool.connection() as conn:
            async with conn.cursor() as cur:
                # Create admins table
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS admins (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(255) NOT NULL UNIQUE,
                        username VARCHAR(255),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                # Create votes table
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS votes (
                        id SERIAL PRIMARY KEY,
                        user_id BIGINT NOT NULL UNIQUE,
                        admin_id INTEGER NOT NULL REFERENCES admins(id) ON DELETE CASCADE,
                        voted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                # Create voting_status table
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS voting_status (
                        id INTEGER PRIMARY KEY DEFAULT 1,
                        is_open BOOLEAN DEFAULT TRUE,
                        CONSTRAINT single_row CHECK (id = 1)
                    )
                """)

                # Add deadline column if it doesn't exist (for existing databases)
                await cur.execute("""
                    DO $$ 
                    BEGIN
                        IF NOT EXISTS (
                            SELECT 1 FROM information_schema.columns 
                            WHERE table_name = 'voting_status' 
                            AND column_name = 'deadline'
                        ) THEN
                            ALTER TABLE voting_status ADD COLUMN deadline TIMESTAMP;
                        END IF;
                    END $$;
                """)

                # Initialize voting status if not exists
                await cur.execute("""
                    INSERT INTO voting_status (id, is_open, deadline) 
                    VALUES (1, TRUE, '2025-12-31 23:59:59'::TIMESTAMP)
                    ON CONFLICT (id) DO NOTHING
                """)
                
                # Update deadline if it doesn't exist or is NULL
                await cur.execute("""
                    UPDATE voting_status 
                    SET deadline = '2025-12-31 23:59:59'::TIMESTAMP 
                    WHERE id = 1 AND deadline IS NULL
                """)

                # Create indexes
                await cur.execute("""
                    CREATE INDEX IF NOT EXISTS idx_votes_user_id ON votes(user_id)
                """)
                await cur.execute("""
                    CREATE INDEX IF NOT EXISTS idx_votes_admin_id ON votes(admin_id)
                """)

    async def add_admin(self, name: str, username: Optional[str] = None) -> int:
        """Add a new admin candidate"""
        async with self.pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("""
                    INSERT INTO admins (name, username)
                    VALUES (%s, %s)
                    ON CONFLICT (name) DO UPDATE SET username = %s
                    RETURNING id
                """, (name, username, username))
                row = await cur.fetchone()
                return row[0] if row else None

    async def remove_admin(self, name: str) -> bool:
        """Remove an admin candidate"""
        async with self.pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("""
                    DELETE FROM admins WHERE name = %s
                """, (name,))
                return cur.rowcount == 1

    async def list_admins(self) -> List[Dict]:
        """Get all admin candidates"""
        async with self.pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("""
                    SELECT id, name, username FROM admins ORDER BY name
                """)
                rows = await cur.fetchall()
                return [
                    {"id": row[0], "name": row[1], "username": row[2]}
                    for row in rows
                ]

    async def get_admin(self, admin_id: int) -> Optional[Dict]:
        """Get admin by ID"""
        async with self.pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("""
                    SELECT id, name, username FROM admins WHERE id = %s
                """, (admin_id,))
                row = await cur.fetchone()
                if row:
                    return {"id": row[0], "name": row[1], "username": row[2]}
                return None

    async def has_voted(self, user_id: int) -> Optional[int]:
        """Check if user has voted and return admin_id"""
        async with self.pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("""
                    SELECT admin_id FROM votes WHERE user_id = %s
                """, (user_id,))
                row = await cur.fetchone()
                return row[0] if row else None

    async def cast_vote(self, user_id: int, admin_id: int) -> bool:
        """Cast a vote (or update existing vote)"""
        async with self.pool.connection() as conn:
            async with conn.cursor() as cur:
                try:
                    await cur.execute("""
                        INSERT INTO votes (user_id, admin_id)
                        VALUES (%s, %s)
                        ON CONFLICT (user_id) DO UPDATE SET admin_id = %s, voted_at = CURRENT_TIMESTAMP
                    """, (user_id, admin_id, admin_id))
                    return True
                except Exception:
                    return False

    async def get_vote_results(self) -> List[Dict]:
        """Get vote results sorted by vote count"""
        async with self.pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("""
                    SELECT 
                        a.id,
                        a.name,
                        a.username,
                        COUNT(v.id) as vote_count
                    FROM admins a
                    LEFT JOIN votes v ON a.id = v.admin_id
                    GROUP BY a.id, a.name, a.username
                    ORDER BY vote_count DESC, a.name ASC
                """)
                rows = await cur.fetchall()
                return [
                    {
                        "id": row[0],
                        "name": row[1],
                        "username": row[2],
                        "vote_count": row[3]
                    }
                    for row in rows
                ]

    async def get_total_votes(self) -> int:
        """Get total number of votes"""
        async with self.pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("SELECT COUNT(*) FROM votes")
                row = await cur.fetchone()
                return row[0] if row else 0

    async def is_voting_open(self) -> bool:
        """Check if voting is open"""
        async with self.pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("""
                    SELECT is_open FROM voting_status WHERE id = 1
                """)
                row = await cur.fetchone()
                return row[0] if row is not None and row[0] is not None else True

    async def get_voting_deadline(self):
        """Get voting deadline"""
        async with self.pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("""
                    SELECT deadline FROM voting_status WHERE id = 1
                """)
                row = await cur.fetchone()
                return row[0] if row else None

    async def set_voting_status(self, is_open: bool):
        """Set voting status"""
        async with self.pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("""
                    UPDATE voting_status SET is_open = %s WHERE id = 1
                """, (is_open,))

    async def get_user_vote(self, user_id: int) -> Optional[Dict]:
        """Get user's vote information"""
        async with self.pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("""
                    SELECT v.admin_id, v.voted_at, a.name
                    FROM votes v
                    JOIN admins a ON v.admin_id = a.id
                    WHERE v.user_id = %s
                """, (user_id,))
                row = await cur.fetchone()
                if row:
                    return {
                        "admin_id": row[0],
                        "voted_at": row[1],
                        "admin_name": row[2]
                    }
                return None

    async def reset_votes(self):
        """Reset all votes"""
        async with self.pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("DELETE FROM votes")

    async def get_winner(self) -> Optional[Dict]:
        """Get the winner (admin with most votes)"""
        results = await self.get_vote_results()
        if results and results[0]['vote_count'] > 0:
            return results[0]
        return None


db = Database()
