"""
ThoughtMate Testing Script
==========================
This script demonstrates how the complete system works with real examples.
Run this after setting up the database and environment.
"""

import os
from thoughtmate_core import (
    ThoughtMate,
    MessageClassifier,
    ThoughtMateMemory,
    ThoughtMateReasoner,
    PersonaStyler
)
from langchain_openai import ChatOpenAI

# Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5433/thought_mate")


# os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY


def print_section(title):
    """Print a formatted section header"""
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70)


def test_individual_components():
    """Test each component separately to understand how they work"""
    
    print_section("TESTING INDIVIDUAL COMPONENTS")
    
    # ========================================================================
    # 1. CLASSIFIER TEST
    # ========================================================================
    print("\n[1] CLASSIFIER - Categorizes messages")
    print("-" * 70)
    print("Purpose: Determines if message is reflection/action/conversation")
    print("Model: gpt-4o-mini (fast & cheap)")
    print("Cost: ~$0.0002 per message\n")
    
    classifier = MessageClassifier(
        ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=OPENAI_API_KEY)
    )
    
    # Test different message types
    test_messages = {
        "reflection": "Note to self: I really enjoyed leading that project last quarter.",
        "action": "Remind me to schedule a meeting with the team next week.",
        "conversation": "I'm not sure whether to pursue MBA or stay in my current role."
    }
    
    for expected_type, message in test_messages.items():
        print(f"\nMessage: '{message}'")
        result = classifier.classify(message)
        print(f"  ✓ Classified as: {result.type.value}")
        print(f"  ✓ Topics: {', '.join(result.topics)}")
        print(f"  ✓ Confidence: {result.confidence:.2f}")
        if result.title:
            print(f"  ✓ Title: {result.title}")
        if result.mode:
            print(f"  ✓ Mode: {result.mode.value}")
        print(f"  Expected: {expected_type} | Match: {'✓' if result.type.value == expected_type else '✗'}")
    
    # ========================================================================
    # 2. MEMORY TEST
    # ========================================================================
    print("\n\n[2] MEMORY - Stores and retrieves context")
    print("-" * 70)
    print("Purpose: Semantic search across past conversations")
    print("Technology: pgvector (PostgreSQL)")
    print("No LLM cost - uses embeddings API\n")
    
    try:
        memory = ThoughtMateMemory(DATABASE_URL)
        print("✓ Memory store connected")
        
        # Store a test memory
        from thoughtmate_core import MemoryEntry, MessageType
        from datetime import datetime
        
        test_memory = MemoryEntry(
            content="I'm thinking about switching to product management",
            type=MessageType.CONVERSATION,
            topics=["career", "product management"],
            timestamp=datetime.now().isoformat(),
            metadata={"role": "user"}
        )
        memory.add_memory(test_memory)
        print("✓ Test memory stored")
        
        # Retrieve it
        results = memory.retrieve_relevant_context("career change", k=3)
        print(f"✓ Retrieved {len(results)} relevant memories")
        
    except Exception as e:
        print(f"✗ Memory test failed: {e}")
        print("  Make sure PostgreSQL is running!")
    
    # ========================================================================
    # 3. REASONER TEST
    # ========================================================================
    print("\n\n[3] REASONER - Generates structured responses")
    print("-" * 70)
    print("Purpose: Main thinking engine with structured outputs")
    print("Model: gpt-4o (best reasoning)")
    print("Cost: ~$0.015 per message\n")
    
    reasoner = ThoughtMateReasoner(
        ChatOpenAI(model="gpt-4o", temperature=0.7, api_key=OPENAI_API_KEY)
    )
    
    test_query = "Should I focus on learning React or Vue.js for my next project?"
    print(f"Query: '{test_query}'")
    
    response = reasoner.reason(
        user_message=test_query,
        retrieved_context=[],  # No context for this test
        conversation_history=[]
    )
    
    print("\nResponse structure:")
    print(f"  ✓ Answer: {response['answer'][:100]}...")
    print(f"  ✓ Actions: {len(response.get('actions', []))} action(s)")
    print(f"  ✓ Insights: {len(response.get('insights', []))} insight(s)")
    print(f"  ✓ Next step: {response.get('next_step')}")
    print(f"  ✓ Confidence: {response.get('confidence')}")
    
    # ========================================================================
    # 4. PERSONA STYLER TEST
    # ========================================================================
    print("\n\n[4] PERSONA STYLER - Adjusts tone")
    print("-" * 70)
    print("Purpose: Changes response style while keeping content")
    print("Model: gpt-4o-mini (fast styling)")
    print("Cost: ~$0.0003 per message\n")
    
    base_response = {
        "answer": "Both options are valid. Consider your team's preference and the job market demand.",
        "actions": [],
        "insights": [],
        "next_step": "reply",
        "confidence": 0.85
    }
    
    personas = ["coach", "challenger", "strategist"]
    for persona_name in personas:
        styler = PersonaStyler(
            ChatOpenAI(model="gpt-4o-mini", temperature=0.8, api_key=OPENAI_API_KEY),
            persona=persona_name
        )
        styled = styler.style_response(base_response)
        print(f"\n{persona_name.upper()}:")
        print(f"  {styled['answer']}")


def test_complete_pipeline():
    """Test the complete ThoughtMate pipeline with realistic scenarios"""
    
    print_section("TESTING COMPLETE THOUGHTMATE PIPELINE")
    
    try:
        thoughtmate = ThoughtMate(
            database_url=DATABASE_URL,
            persona="coach",
            openai_api_key=OPENAI_API_KEY
        )
        print("✓ ThoughtMate initialized\n")
    except Exception as e:
        print(f"✗ Initialization failed: {e}")
        return
    
    # ========================================================================
    # SCENARIO 1: Career Decision
    # ========================================================================
    print_section("SCENARIO 1: Career Decision Journey")
    
    career_conversation = [
        "I'm thinking about switching from engineering to product management.",
        "Note to self: I really enjoyed leading the mobile app project last quarter.",
        "What skills should I focus on developing for this transition?",
        "Add a task: Schedule coffee chats with 3 PMs this month"
    ]
    
    print("\nThis scenario demonstrates:")
    print("  • Initial exploration (conversation)")
    print("  • Reflection capture (auto-saved to Library)")
    print("  • Advice seeking (uses context from reflection)")
    print("  • Action extraction (creates task)")
    print()
    
    for i, message in enumerate(career_conversation, 1):
        print(f"\n--- Turn {i} ---")
        result = thoughtmate.process_message(message)
        
        # Brief summary of what happened
        classification = result['classification']
        print(f"\n📊 What happened:")
        print(f"  • Classified as: {classification['type']}")
        print(f"  • Context retrieved: {result['retrieved_context_count']} items")
        if classification['type'] == 'reflection':
            print(f"  • ✓ Auto-saved to Library")
        
        input("\nPress Enter for next message...")
    
    # ========================================================================
    # SCENARIO 2: Project Planning
    # ========================================================================
    print_section("SCENARIO 2: Project Planning")
    
    project_conversation = [
        "I need to plan a product launch for Q2.",
        "Note to self: Last launch failed because we didn't involve marketing early enough.",
        "What should be my first three steps?",
    ]
    
    print("\nThis scenario demonstrates:")
    print("  • Memory recall from previous scenario")
    print("  • Learning from past mistakes (reflection)")
    print("  • Actionable planning")
    print()
    
    for i, message in enumerate(project_conversation, 1):
        print(f"\n--- Turn {i} ---")
        result = thoughtmate.process_message(message)
        input("\nPress Enter for next message...")
    
    # ========================================================================
    # SCENARIO 3: Persona Switching
    # ========================================================================
    print_section("SCENARIO 3: Persona Switching Demo")
    
    print("\nSame question, different personas:\n")
    
    question = "Should I take the safe corporate job or the risky startup opportunity?"
    
    personas = ["coach", "challenger", "strategist"]
    for persona in personas:
        print(f"\n{'='*70}")
        print(f"PERSONA: {persona.upper()}")
        print('='*70)
        thoughtmate.change_persona(persona)
        result = thoughtmate.process_message(question)
        input("\nPress Enter for next persona...")


def test_memory_retrieval():
    """Test how memory retrieval works"""
    
    print_section("TESTING MEMORY RETRIEVAL")
    
    try:
        thoughtmate = ThoughtMate(
            database_url=DATABASE_URL,
            persona="coach",
            openai_api_key=OPENAI_API_KEY
        )
    except Exception as e:
        print(f"✗ Initialization failed: {e}")
        return
    
    # Add some memories
    print("\n1. Adding memories about different topics...\n")
    
    memory_building_messages = [
        "Note to self: I work best in the mornings between 8-11am.",
        "I'm considering learning machine learning.",
        "Note to self: My team responds well to visual presentations.",
        "I want to improve my public speaking skills.",
        "Note to self: Budget is always tight in Q4.",
    ]
    
    for msg in memory_building_messages:
        print(f"  Adding: '{msg}'")
        thoughtmate.process_message(msg)
    
    print("\n✓ Memories added\n")
    
    # Now test retrieval
    print("2. Testing retrieval with different queries...\n")
    
    test_queries = [
        "When am I most productive?",
        "What should I learn next?",
        "How should I present to my team?",
    ]
    
    for query in test_queries:
        print(f"\nQuery: '{query}'")
        print("-" * 70)
        
        # Retrieve relevant context
        retrieved = thoughtmate.memory.retrieve_relevant_context(query, k=3)
        
        print(f"Retrieved {len(retrieved)} relevant memories:")
        for i, doc in enumerate(retrieved, 1):
            print(f"  {i}. {doc.page_content}")
            print(f"     Relevance: ★★★ (semantic similarity)")
        
        # Now send the query and see how it uses the context
        print(f"\nAsking ThoughtMate...")
        result = thoughtmate.process_message(query)


# ============================================================================
# EXAMPLE PROMPT LISTS FOR DIFFERENT USE CASES
# ============================================================================

# Career exploration prompts
CAREER_PROMPTS = [
    "I'm feeling stuck in my current role as a software engineer.",
    "Note to self: I enjoyed the mentoring aspect of being a senior developer.",
    "Should I pursue management or stay on the technical track?",
    "What are the pros and cons of each path?",
    "Remind me to talk to my manager about career growth next week.",
]

# Learning journey prompts
LEARNING_PROMPTS = [
    "I want to learn data science but don't know where to start.",
    "Note to self: I learn best through hands-on projects, not videos.",
    "What's a good first project to build?",
    "Create a task: Dedicate 30 minutes daily to learning Python.",
    "How can I stay motivated when learning gets tough?",
]

# Decision-making prompts
DECISION_PROMPTS = [
    "I got two job offers and can't decide which to take.",
    "Note to self: Offer A pays more but Offer B has better work-life balance.",
    "What factors should I consider beyond salary?",
    "Note to self: My partner prefers I take the one with less travel.",
    "Help me think through this decision systematically.",
]

# Project planning prompts
PROJECT_PROMPTS = [
    "I need to plan a marketing campaign for our new product launch.",
    "Note to self: Last campaign failed because we started too late.",
    "What should my timeline look like?",
    "Add task: Get budget approval by end of week.",
    "Who should be on the core team for this?",
]

# Personal growth prompts
GROWTH_PROMPTS = [
    "I want to become a better leader.",
    "Note to self: I struggle with giving critical feedback.",
    "What's one thing I can practice this week?",
    "Remind me to ask for feedback from my team in two weeks.",
    "How do great leaders handle difficult conversations?",
]


def run_scenario(thoughtmate, scenario_name, prompts):
    """Run a complete scenario with a list of prompts"""
    print_section(f"SCENARIO: {scenario_name}")
    
    for i, prompt in enumerate(prompts, 1):
        print(f"\n{'='*70}")
        print(f"Message {i}/{len(prompts)}")
        print('='*70)
        thoughtmate.process_message(prompt)
        
        if i < len(prompts):
            input("\nPress Enter for next message...")


def main():
    """Main test runner"""
    print("""
    ╔══════════════════════════════════════════════════════════════════╗
    ║                                                                  ║
    ║              ThoughtMate Testing & Demo Script                   ║
    ║                                                                  ║
    ║  This script will walk you through how ThoughtMate works         ║
    ║                                                                  ║
    ╚══════════════════════════════════════════════════════════════════╝
    """)
    
    print("\nWhat would you like to test?\n")
    print("1. Individual Components (understand each piece)")
    print("2. Complete Pipeline (see it all working together)")
    print("3. Memory Retrieval (how context is recalled)")
    print("4. Run Specific Scenario")
    print("5. Run All Tests")
    
    choice = input("\nEnter choice (1-5): ").strip()
    
    if choice == "1":
        test_individual_components()
    
    elif choice == "2":
        test_complete_pipeline()
    
    elif choice == "3":
        test_memory_retrieval()
    
    elif choice == "4":
        # Initialize ThoughtMate
        try:
            thoughtmate = ThoughtMate(
                database_url=DATABASE_URL,
                persona="coach",
                openai_api_key=OPENAI_API_KEY
            )
        except Exception as e:
            print(f"✗ Initialization failed: {e}")
            return
        
        print("\nAvailable scenarios:")
        print("1. Career Exploration")
        print("2. Learning Journey")
        print("3. Decision Making")
        print("4. Project Planning")
        print("5. Personal Growth")
        
        scenario_choice = input("\nChoose scenario (1-5): ").strip()
        
        scenarios = {
            "1": ("Career Exploration", CAREER_PROMPTS),
            "2": ("Learning Journey", LEARNING_PROMPTS),
            "3": ("Decision Making", DECISION_PROMPTS),
            "4": ("Project Planning", PROJECT_PROMPTS),
            "5": ("Personal Growth", GROWTH_PROMPTS),
        }
        
        if scenario_choice in scenarios:
            name, prompts = scenarios[scenario_choice]
            run_scenario(thoughtmate, name, prompts)
        else:
            print("Invalid choice")
    
    elif choice == "5":
        test_individual_components()
        input("\n\nPress Enter to continue to next test...")
        test_complete_pipeline()
        input("\n\nPress Enter to continue to next test...")
        test_memory_retrieval()
    
    else:
        print("Invalid choice")


if __name__ == "__main__":
    # Make sure to set your API key at the top of this file!
    if OPENAI_API_KEY == "your-api-key-here":
        print("\n⚠️  WARNING: Please set your OPENAI_API_KEY at the top of this file!")
        print("   Edit the OPENAI_API_KEY variable with your actual key.\n")
    else:
        main()
