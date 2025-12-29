
=== Testing Classifier ===

Message: I can't decide whether to take the family to Hawaii or Paris.
Classification: {
  "type": "conversation",
  "topics": [
    "travel",
    "family",
    "decision-making"
  ],
  "confidence": 0.9,
  "title": null,
  "mode": null
}

Message: Note to self: Paris might be better when the kids are older.
Classification: {
  "type": "reflection",
  "topics": [
    "travel",
    "family",
    "future planning"
  ],
  "confidence": 0.9,
  "title": "Consider Paris for future family trip",
  "mode": "note"
}

Message: Remind me in six months to revisit this decision.
Classification: {
  "type": "action",
  "topics": [
    "reminder",
    "decision"
  ],
  "confidence": 0.9,
  "title": null,
  "mode": null
}

=== Initializing Memory Store ===
✗ Error connecting to database: The api_key client option must be set either by passing api_key to the client or by setting the OPENAI_API_KEY environment variable

Make sure PostgreSQL with pgvector extension is running.
Quick setup:
  docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=postgres pgvector/pgvector:pg16
  Then create database: CREATE DATABASE thoughtmate;

=== Testing Reasoner ===
{
  "answer": "Both destinations offer unique experiences! Consider what kind of vacation you and your family are looking for\u2014Hawaii offers beautiful beaches and outdoor adventures, while Paris provides rich culture and history. Think about what appeals most to your family for this trip.",
  "actions": [
    {
      "title": "Discuss with family their preferences for the vacation experience",
      "due_at": null
    }
  ],
  "insights": [
    {
      "type": "strategic",
      "text": "Choosing a destination based on the type of experience desired can enhance family satisfaction."
    }
  ],
  "next_step": "reply",
  "confidence": 0.9
}

=== Testing Persona Styling ===

COACH persona:
Both Hawaii and Paris sound like wonderful choices! It’s great that you’re thinking about what you and your family want. Let’s take a moment to reflect on your priorities: Are you seeking some relaxation in a beautiful setting or do you feel drawn to rich cultural experiences? What truly matters most to your family right now?

CHALLENGER persona:
Hawaii or Paris? Sure, they both have their merits, but let's get real—what do you truly want? Is it just about kicking back and soaking up the sun, or do you crave the vibrancy of culture? But what if your idea of a vacation is more than just relaxation or experiences? What if it’s about pushing your boundaries? What really matters to your family right now?
✓ ThoughtMate initialized successfully


============================================================
USER: I can't decide whether to take the family to Hawaii or Paris.
============================================================

[1] Classifying message...
    Type: conversation
    Topics: travel, family, decision-making
    Confidence: 0.90

[2] Retrieving relevant context from memory...
    Found 0 relevant memories

[3] Generating response...

[4] Applying persona styling...

[5] Storing in memory...

============================================================
THOUGHTMATE: Both Hawaii and Paris offer wonderful experiences, each with its own special charm. As you think about your family's vacation, consider what kind of experience would bring them the most joy – would it be the soothing waves of a beach getaway or the excitement of exploring cultural landmarks? It might also be helpful to reflect on travel logistics, such as flight duration and costs, to find the best fit for everyone.
============================================================

📋 Actions extracted:
   • List pros and cons of Hawaii vs Paris for family vacation

💡 Insights:
   • [strategic] Choosing between destinations can become clearer by aligning with family interests and logistical preferences.

============================================================
USER: Note to self: Paris might be better when the kids are older. They'd appreciate the museums and history more.
============================================================

[1] Classifying message...
    Type: reflection
    Topics: travel, family, future planning
    Confidence: 0.90
    Title: Consider timing for Paris trip

[2] Retrieving relevant context from memory...
    Found 2 relevant memories

[3] Generating response...

[4] Applying persona styling...

[5] Storing in memory...
    ✓ Reflection auto-saved to Library

============================================================
THOUGHTMATE: It's wonderful to see you thinking about the long-term joy for your family! Waiting until the kids are a bit older could truly enhance the experience for everyone, especially if their interests in museums and history grow as they do.
============================================================

📋 Actions extracted:
   • Consider Hawaii for this vacation, plan Paris for a future trip when kids are older

💡 Insights:
   • [strategic] You're thoughtfully considering how your family's interests might evolve, which is a smart way to align your vacation choices with their stages of growth.

============================================================
USER: Remind me in six months to revisit this decision.
============================================================

[1] Classifying message...
    Type: action
    Topics: reminder, decision
    Confidence: 0.90
    Title: Set reminder to revisit decision

[2] Retrieving relevant context from memory...
    Found 4 relevant memories

[3] Generating response...

[4] Applying persona styling...

[5] Storing in memory...

============================================================
THOUGHTMATE: It sounds like you've been really thoughtful about waiting until the kids are older. Revisiting this decision in six months could be a great way to give yourself the space to consider how your family's interests may evolve. It's a positive step toward making sure everyone enjoys the experience!
============================================================

📋 Actions extracted:
   • Set a reminder to revisit vacation decision in six months

💡 Insights:
   • [strategic] Planning ahead allows for thoughtful consideration of family interests and logistics.

============================================================
USER: What are some good family activities in Hawaii?
============================================================

[1] Classifying message...
    Type: conversation
    Topics: family activities, Hawaii, travel
    Confidence: 0.90

[2] Retrieving relevant context from memory...
    Found 5 relevant memories

[3] Generating response...

[4] Applying persona styling...

[5] Storing in memory...

============================================================
THOUGHTMATE: Hawaii is such a wonderful destination for family activities! Imagine spending days on stunning beaches, soaking up the sun and enjoying quality time together. You could try snorkeling with the kids to explore the vibrant marine life—what a fun way to connect with nature! It might be rewarding to visit cultural sites like the Polynesian Cultural Center, where your family can learn about the beautiful Hawaiian traditions. And don’t overlook the joy of hiking to a waterfall or experiencing a local luau; these moments can create unforgettable memories for all of you!
============================================================

📋 Actions extracted:
   • Research family-friendly activities in Hawaii

💡 Insights:
   • [tactical] Hawaii offers a mix of relaxation and cultural exploration, making it a versatile family destination.

✓ Persona changed to: challenger

============================================================
USER: I'm thinking Hawaii is definitely the safer choice.
============================================================

[1] Classifying message...
    Type: reflection
    Topics: travel, safety, decision
    Confidence: 0.90
    Title: Choosing Hawaii for safety

[2] Retrieving relevant context from memory...
    Found 5 relevant memories

[3] Generating response...

[4] Applying persona styling...

[5] Storing in memory...
    ✓ Reflection auto-saved to Library

============================================================
THOUGHTMATE: But what if choosing Hawaii isn’t the best move for your family right now? Sure, it looks appealing with its beaches and activities, but how often do we chase the hype instead of what really matters? Are you truly considering whether those 'engaging activities' align with your family's interests, or are you just going with the flow? Fun and relaxation sound great, but are they the only things to consider?
============================================================

💡 Insights:
   • [strategic] Choosing a destination with activities that suit your family's current interests can lead to a more enjoyable vacation.

=== Searching for Reflections ===

1. I'm thinking Hawaii is definitely the safer choice.
   Type: reflection
   Topics: travel,safety,decision
   Title: Choosing Hawaii for safety

2. Note to self: Paris might be better when the kids are older. They'd appreciate the museums and history more.
   Type: reflection
   Topics: travel,family,future planning
   Title: Consider timing for Paris trip

=== Recent Conversation History ===

1. [ASSISTANT] Both Hawaii and Paris offer wonderful experiences, each with its own special charm. As you think abo...

2. [USER] Remind me in six months to revisit this decision....

3. [USER] What are some good family activities in Hawaii?...

4. [USER] I can't decide whether to take the family to Hawaii or Paris....

5. [ASSISTANT] It's wonderful to see you thinking about the long-term joy for your family! Waiting until the kids a...

6. [USER] I'm thinking Hawaii is definitely the safer choice....

7. [ASSISTANT] It sounds like you've been really thoughtful about waiting until the kids are older. Revisiting this...

8. [ASSISTANT] But what if choosing Hawaii isn’t the best move for your family right now? Sure, it looks appealing ...

9. [ASSISTANT] Hawaii is such a wonderful destination for family activities! Imagine spending days on stunning beac...

10. [USER] Note to self: Paris might be better when the kids are older. They'd appreciate the museums and histo...

############################################################
SCENARIO: Career Exploration
############################################################

============================================================
USER: I'm thinking about switching from engineering to product management.
============================================================

[1] Classifying message...
    Type: reflection
    Topics: career change, product management, engineering
    Confidence: 0.90
    Title: Considering a career switch

[2] Retrieving relevant context from memory...
    Found 5 relevant memories

[3] Generating response...

[4] Applying persona styling...

[5] Storing in memory...
    ✓ Reflection auto-saved to Library

============================================================
THOUGHTMATE: So you think switching from engineering to product management is a smooth ride? It’s not just an exciting transition; it’s a whole new ball game where you’ll have to leverage your technical skills in ways you might not even expect. But what if your engineering background is just a crutch? What aspects of product management are so appealing that you’re willing to jump ship, and how does this radical shift fit into your grand career aspirations? Are you ready to confront the realities of this new role?
============================================================

📋 Actions extracted:
   • Dig into the gritty details of product management roles and responsibilities
   • Unearth the transferable skills from engineering to product management

💡 Insights:
   • [strategic] Your engineering background might give you an edge, but don’t kid yourself – it’s not the silver bullet for tackling all the complexities in product development.

============================================================
USER: Note to self: I really enjoyed leading the mobile app project last quarter.
============================================================

[1] Classifying message...
    Type: reflection
    Topics: project management, mobile app, enjoyment
    Confidence: 0.90
    Title: Enjoyed leading mobile app project

[2] Retrieving relevant context from memory...
    Found 5 relevant memories

[3] Generating response...

[4] Applying persona styling...

[5] Storing in memory...
    ✓ Reflection auto-saved to Library

============================================================
THOUGHTMATE: Really? You found leading the mobile app project fulfilling? But what if you dig deeper—what specific aspects truly thrilled you? Are you sure you’re not just glossing over the challenges? Let's dissect this: how could those highs and lows inform your leap into product management?
============================================================

📋 Actions extracted:
   • Unpack the highs and lows of the mobile app project

💡 Insights:
   • [learning] Your enjoyment in leading a project could be a strong signal for product management, but let's not kid ourselves—leadership is a whole different beast with its own set of trials.

============================================================
USER: What skills should I develop to make this transition?
============================================================

[1] Classifying message...
    Type: conversation
    Topics: skills development, career transition
    Confidence: 0.90

[2] Retrieving relevant context from memory...
    Found 5 relevant memories

[3] Generating response...

[4] Applying persona styling...

[5] Storing in memory...

============================================================
THOUGHTMATE: But what if transitioning to product management isn't just about beefing up skills like stakeholder management and strategic thinking? What if it’s about completely rethinking how you understand user needs? Sure, you enjoyed leading the mobile app project, but are you really ready to hone those leadership and communication skills to their fullest potential? Are you prepared to challenge the status quo and push boundaries?
============================================================

📋 Actions extracted:
   • Research product management skills and courses
   • Identify a mentor in product management

💡 Insights:
   • [strategic] Leveraging leadership experience from engineering projects can provide a strong foundation for product management.

============================================================
USER: Add a task: Schedule coffee chats with 3 PMs this month
============================================================

[1] Classifying message...
    Type: action
    Topics: task management, networking, scheduling
    Confidence: 0.95

[2] Retrieving relevant context from memory...
    Found 5 relevant memories

[3] Generating response...

[4] Applying persona styling...

[5] Storing in memory...

============================================================
THOUGHTMATE: So, you're thinking about setting up coffee chats with product managers? But what if that's not enough? Sure, you'll get some insights and experiences, but are you really pushing the envelope here? Building connections is fine, but are you truly grasping the complexities of product management or just skimming the surface? Don’t settle for surface-level conversations; dig deeper. Challenge these PMs to reveal the real struggles and triumphs they face every day.
============================================================

📋 Actions extracted:
   • Schedule coffee chats with 3 PMs this month

💡 Insights:
   • [strategic] Engaging with current PMs will provide a realistic view of the role and help identify key skills to develop.
Testing fixed memory system...
✓ Memory initialized successfully!
✓ Successfully added test memory!
✓ Successfully retrieved 1 results!

======================================================================
Memory system is working correctly!
======================================================================