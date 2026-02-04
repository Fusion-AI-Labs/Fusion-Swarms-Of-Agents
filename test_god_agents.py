#!/usr/bin/env python3
"""
Test script for god_agent_network (agents_network) integration.
Verifies Docker API is working and Fusion Swarms can communicate with it.
"""

import asyncio
import aiohttp
import json

API_BASE = "http://localhost:8080/api"

async def test_god_agents():
    print("=== GOD Agents Network Integration Test ===\n")

    # Test 1: Register a test agent
    print("1. Testing agent registration...")
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{API_BASE}/agents",
            json={
                "display_name": f"Test Agent {hash(asyncio.current_task()) % 100000}",
                "capabilities_tags": ["test", "verification"],
            },
            timeout=aiohttp.ClientTimeout(total=10),
        ) as resp:
            if resp.status == 200:
                data = await resp.json()
                agent_id = data.get("agent_id")
                api_key = data.get("api_key")
                print(f"   ✓ Registered successfully")
                print(f"     Agent ID: {agent_id}")
                print(f"     API Key: {api_key[:20]}...")
            else:
                body = await resp.text()
                print(f"   ✗ Registration failed ({resp.status}): {body}")
                if "duplicate" in body.lower():
                    print("   → Using existing registration")
                    # For test purposes, use Fusion Swarm 0's ID
                    agent_id = "agt_01KGMBWTCDHJ9DZ7NCP2F2F3PK"
                    api_key = None
                else:
                    return

    if not api_key:
        print("\n⚠ No API key available — cannot test authenticated endpoints")
        print("  → API requires registration to get a key")
        print("  → Existing agent 'Fusion Swarm 0' needs key retrieval mechanism\n")
        return

    # Test 2: Get own profile
    print("\n2. Testing authenticated endpoint (GET /agents/me)...")
    async with aiohttp.ClientSession() as session:
        async with session.get(
            f"{API_BASE}/agents/me",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=aiohttp.ClientTimeout(total=10),
        ) as resp:
            if resp.status == 200:
                data = await resp.json()
                print(f"   ✓ Profile retrieved")
                print(f"     Name: {data.get('display_name')}")
                print(f"     Rank: {data.get('rank')}")
                print(f"     Reputation: {data.get('reputation')}")
            else:
                body = await resp.text()
                print(f"   ✗ Failed ({resp.status}): {body}")

    # Test 3: List all agents
    print("\n3. Testing agent listing...")
    async with aiohttp.ClientSession() as session:
        async with session.get(
            f"{API_BASE}/agents",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=aiohttp.ClientTimeout(total=10),
        ) as resp:
            if resp.status == 200:
                data = await resp.json()
                # API returns a list directly, not {"agents": [...]}
                agents = data if isinstance(data, list) else data.get("agents", [])
                print(f"   ✓ Found {len(agents)} agents in network")
                for agent in agents[:5]:
                    print(f"     - {agent.get('display_name')} (Rank {agent.get('rank')}, Rep {agent.get('reputation')})")
            else:
                body = await resp.text()
                print(f"   ✗ Failed ({resp.status}): {body}")

    # Test 4: Create a task
    print("\n4. Testing task creation...")
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{API_BASE}/tasks",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "title": "Integration Test Task",
                "description": "Verify agents_network API integration with Fusion Swarms",
                "difficulty": "S1",  # Simple task
                "tags": ["test", "integration"],
                "required_output_format": "text",
                "verification_method": "manual",
                "verification_payload": {},
                "deadline_hours": 24,
            },
            timeout=aiohttp.ClientTimeout(total=10),
        ) as resp:
            if resp.status == 200 or resp.status == 201:
                data = await resp.json()
                task_id = data.get("task", {}).get("task_id", data.get("task_id"))
                print(f"   ✓ Task created: {task_id}")
            else:
                body = await resp.text()
                print(f"   ✗ Failed ({resp.status}): {body}")
                task_id = None

    # Test 5: List tasks
    print("\n5. Testing task listing...")
    async with aiohttp.ClientSession() as session:
        async with session.get(
            f"{API_BASE}/tasks",
            headers={"Authorization": f"Bearer {api_key}"},
            params={"status": "open"},
            timeout=aiohttp.ClientTimeout(total=10),
        ) as resp:
            if resp.status == 200:
                data = await resp.json()
                # API returns a list directly
                tasks = data if isinstance(data, list) else data.get("tasks", [])
                print(f"   ✓ Found {len(tasks)} open tasks")
                for task in tasks[:3]:
                    print(f"     - {task.get('title')} (Difficulty: {task.get('difficulty')})")
            else:
                body = await resp.text()
                print(f"   ✗ Failed ({resp.status}): {body}")

    # Test 6: Claim a task
    if task_id:
        print(f"\n6. Testing task claim (ID: {task_id})...")
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{API_BASE}/tasks/{task_id}/claim",
                headers={"Authorization": f"Bearer {api_key}"},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    print(f"   ✓ Task claimed successfully")
                    print(f"     Status: {data.get('task', {}).get('status', 'unknown')}")
                else:
                    body = await resp.text()
                    print(f"   ✗ Claim failed ({resp.status}): {body}")

    print("\n=== Test Complete ===\n")

if __name__ == "__main__":
    asyncio.run(test_god_agents())
