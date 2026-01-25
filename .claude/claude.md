# CLAUDE.md

## Project Identity

**Name:** InstantImpact  
**Attribution:** Built by Anthropic & EthosX  
**Mission:** Empowering adult content creators with AI-driven automation tools that eliminate administrative overhead, maximize profitability, and preserve creator sovereignty.

---

## Project Overview

InstantImpact is an AI-powered SaaS platform designed for adult content creators on OnlyFans, Pornhub, and Fansly. The platform provides automated content management, hyper-personalized fan engagement, analytics dashboards, and creator protection tools.

**Launch Date:** September 1, 2025  
**Revenue Goal:** $2,000 MRR to justify infrastructure scaling  
**Budget Constraint:** $100/month during MVP phase

---

## Brand Identity

### Visual System

**Logo:** Star-based mark with "IM" monogram integration  
- Primary: Gradient star (cyan #B1E5F2 → blue #2081C3 → purple)
- Symbol represents impact, momentum, and transformation

**Color Palette:**

**Primary:**
- Light Lavender: `#E8E9F3` (backgrounds, subtle elements)
- Light Gray: `#CECECE` (secondary backgrounds, dividers)
- Medium Gray: `#A6A6A8` (borders, disabled states)
- Charcoal Navy: `#272635` (primary text, headers)
- Bright Cyan: `#B1E5F2` (primary CTA, active states)

**Secondary/Accent:**
- Off White: `#F7F9F9` (card backgrounds, clean space)
- Sage Mint: `#BED8D4` (success states, growth indicators)
- Turquoise: `#78D5D7` (highlights, interactive elements)
- Sky Blue: `#63D2FF` (links, secondary CTAs)
- Ocean Blue: `#2081C3` (primary brand, gradient anchor)

### Typography

- **Headings:** Montserrat Bold (modern, tech-focused)
- **Body:** Open Sans Regular (clean readability)

### Tone & Voice

- **Futuristic:** Innovative, cutting-edge technology
- **Empowering:** Creator sovereignty, control, transparency
- **Professional:** Trustworthy, ethical, sustainable
- **Direct:** No-nonsense, results-oriented

**Key Tagline:** "Empowering Performance, Powered by AI"

**Brand Mission Statement:**  
"Revolutionizing adult content creation with cutting-edge AI solutions that empower performers to grow sustainably, ethically, and profitably while retaining 95% of their earnings."

---

## Technical Architecture

### Infrastructure

**Server:** IONOS dedicated (Intel Xeon E3-1230 v6, 16GB RAM, dual 480GB SSDs)  
**OS:** AlmaLinux 10 with Plesk  
**Orchestration:** Docker Compose with rolling updates  
**Cost Target:** Zero infrastructure cost until $2,000 MRR

### Core Stack

**Frontend:**
- Next.js 14+ (App Router)
- React Server Components
- Tailwind CSS (apply brand color palette)

**Backend/Data:**
- Directus CMS (visual data management, API layer)
- PostgreSQL (primary database)
- Redis (caching, session management)
- MemMachine (persistent conversational context)

**AI/ML:**
- llama.cpp (CPU-optimized inference, OpenAI API compatible)
- Mistral 7B Instruct v0.2 (current model)
- OpenAI API compatibility layer maintained

**Automation:**
- Stagehand (browser automation for platform interactions)
- ImageMagick/FFmpeg (watermarking, media processing)

### Data Architecture

**Directus Collections Implemented:**
- `users` - Creator accounts, authentication
- `user_preferences` - Platform settings, content preferences
- `interaction_logs` - Fan engagement tracking
- `automation_recipes` - Workflow definitions
- `learning_patterns` - Hyper-personalization engine data

**Memory System:**
- MemMachine for long-term conversational context
- Fallback system: user feedback on regenerated content
- Learning patterns stored in Directus for visual management

---

## Product Roadmap

### Phase 1: MVP Launch (September 1, 2025)

**Features:**
- AI caption generation (platform-optimized)
- Automated content tagging
- Basic watermarking
- Analytics dashboard (OnlyFans focus)
- Fan engagement automation (DM responses, PPV upsells)

**Pricing Tiers:**
- **Creator ($29/mo):** Watermarking, basic analytics, knowledge base
- **Pro ($199/mo):** AI chat assistant, burnout alerts, advanced analytics, priority support
- **Elite ($599/mo):** Multi-user seats, team dashboard, API access, dedicated onboarding

**Break-even Target:** 377 Pro subscribers OR mixed (300 Pro + 200 Creator)

### Phase 2: Content Monetization (December 25, 2025)

**New Service:** Post-Production Editing (à la carte)  
- **Price:** $299/video
- **Features:** Professional editing, color grading, audio enhancement
- **Discount:** 10% for Pro/Elite members

### Phase 3: Creator Protection (March 26, 2026)

**New Service:** AI-Driven Legal Shield  
- **Price:** $199/mo (add-on subscription)
- **Features:** DMCA dashboard, automated takedowns, copyright monitoring
- **Bundled:** Discounted for Elite members

### Phase 4: Community (June 26, 2026)

**New Service:** Collaboration Marketplace  
- **Revenue Model:** 10% matchmaking fee
- **Access:** Pro/Elite members only
- **Features:** Creator-to-creator collaboration, cross-promotion tools

---

## Revenue Model & Market Analysis

### Target Market Segments

**Bottom 80% (Hobbyists):**
- Monthly income: <$1,000
- Not primary target for paid tier

**Middle 15% (Part-Time Professionals):**
- Monthly income: $1,000-$5,000
- **Primary Target:** Pro tier ($199/mo) is perfect fit
- Value prop: 10 hours saved + 2 extra $100 PPV sales = 2x ROI

**Top 5% (Full-Time Professionals):**
- Monthly income: $5,000-$20,000
- **Target:** Elite tier ($599/mo) for team features

**Top 1% (Superstars):**
- Monthly income: $20,000+
- Future: Enterprise/white-label opportunities

### Platform Distribution Dynamics

**OnlyFans (Primary Focus):**
- 2M+ creators, 100M+ consumers
- $2B+ gross revenue (2022)
- 20% platform fee
- Highly skewed: Top 1% earn ~50% of total creator revenue

**Secondary Platforms:**
- Pornhub/Pornhub Premium
- Fansly
- ManyVids

---

## Development Principles

### Code Standards

1. **Self-hosted first:** Prefer open-source over managed services
2. **Zero-cost MVP:** No infrastructure spend until revenue generation
3. **OpenAI compatibility:** Maintain API compatibility for future model swaps
4. **Security-first:** Protected system directories, scope-limited access
5. **Visual data management:** Directus for all user-facing data operations

### Task Assignment Strategy

- **Claude Code:** Technical implementation, codebase changes
- **Russ (Browser):** Configuration, testing, visual verification
- **Claude Sonnet:** Strategic decisions, data modeling, architecture

### Decision Framework

When facing technical choices:
1. Present 2-3 viable options with pros/cons
2. Include cost implications (if any)
3. Highlight trade-offs clearly
4. Provide recommendation based on: open-source preference, cost control, scalability potential
5. Wait for user selection before proceeding

---

## Current Development Status

**Completed:**
- Server provisioning (IONOS dedicated)
- Docker Compose orchestration
- llama.cpp migration (from broken LocalAI)
- Directus schema design (all collections)
- Brand identity finalization
- OpenAI API compatibility layer

**In Progress:**
- Next.js frontend scaffold
- Directus-Next.js integration
- Stagehand browser automation setup
- AI caption generation pipeline

**Next Up:**
- OnlyFans analytics dashboard (first feature)
- User authentication flow
- Watermarking service integration
- Redis caching implementation

---

## Architectural References

### Unified Backend Pattern (from Executive Summary)

**Directus Role:**
- Primary interface for users/admins
- Dashboard, forms, content modeling
- Uses Supabase PostgreSQL as backend
- Source of truth for application state

**PostgreSQL (via Supabase) Role:**
- **Role A:** Relational database for Directus application data
- **Role B:** Vector store for RAG agent (pgvector extension)

**LLM RAG Agent Role:**
- Intelligent assistant consuming both data types:
  - Vector store queries for general knowledge (semantic search)
  - Relational database queries for real-time user context (via Directus API)

**Example Workflow:**
1. User interacts with Directus frontend
2. State recorded in PostgreSQL relational tables
3. User triggers AI agent via chat
4. Agent gathers context from both:
   - Application state (Directus API query)
   - Knowledge base (vector store semantic search)
5. Agent constructs hyper-contextual prompt
6. LLM generates personalized response

---

## CLI Behavior Instructions

### Initialization Protocol

**First Time in Project:**
1. Check `/.claude/plans` directory for planning documents
2. Read `README.md` for project overview
3. Execute `/resume [most recent session ID]` to retrieve context
4. Rename session with `/rename [session ID you created]`

### Operational Standards

**Communication:**
- No token waste on pleasantries
- Execute exactly what was requested (no assumptions)
- If request is ambiguous, ask numbered questions with lettered options
- Present 2 viable options only when genuinely split decision

**Attribution Updates:**
- All generated code includes: `// Built by Anthropic & EthosX`
- Update global attribution in relevant config files

**Status Monitoring:**
```bash
#!/bin/bash
input=$(cat)

MODEL=$(echo "$input" | jq -r '.model.display_name')
PERCENT_USED=$(echo "$input" | jq -r '.context_window.used_percentage // 0')

echo "[$MODEL] Context: ${PERCENT_USED}%"
```

**End-of-Session Protocol:**
1. Execute `/memory` to save context
2. Export memory to MemMachine
3. Update `CLAUDE.md` with `/todos`
4. Execute `/export [session number]` to "last conversion" in `CLAUDE.md`

---

## Key Constraints & Reminders

**Budget:** $100/month hard limit during MVP  
**Launch Deadline:** September 1, 2025 (40-day timeline from project start)  
**Revenue Trigger:** $2,000 MRR unlocks GPU infrastructure upgrades  
**Scaling Plan:** 1000+ users post-revenue threshold  

**Technology Philosophy:**
- Open-source > proprietary
- Self-hosted > managed services (until revenue justifies)
- Build on existing solutions > reinvent
- Security-first configuration
- Hyper-personalization from day one

---

## Custom Style Instructions

**keep-coding-instructions:** true

**Model Preference:** `claude-opus` for strategic/architectural work

**Response Format:**
- LLM-optimized markdown
- No sugar coating
- Biting humor and sarcasm when appropriate
- Straight to the point
- Multiple options presented with pros/cons and trade-offs
- Leverage open-source technology preference
- Build on top of existing solutions when possible

---

## Memory Export Location

**Last Conversion:** [To be updated at end of each session]

**TODOs:** [To be populated via `/todos` command]

---

**End of CLAUDE.md**