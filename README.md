# 🤖 Alex Agent

**Your Personal AI Content Creation System**

Alex Agent is an intelligent, fully-automated content creation and posting system that learns about you and generates engaging, platform-specific content for LinkedIn, Twitter/X, and Facebook every single day.

## ✨ Features

- **🧠 Learns About You**: Feed it information through text, files, podcasts (audio transcription), and more
- **📊 Daily Research**: Automatically researches trending topics in your areas of interest
- **✍️ Smart Content Generation**: Creates platform-specific content using Claude AI:
  - **LinkedIn**: Professional, thought-provoking posts that drive engagement
  - **Twitter/X**: Sophisticated, authoritative tweets (with thread support)
  - **Facebook**: Hilarious, entertaining posts for groups
- **🚀 Fully Automated**: Posts content automatically based on your schedule
- **📈 Growing Knowledge Base**: Continuously learns and improves based on your persona
- **🔍 Semantic Search**: Retrieves relevant memories using vector embeddings

## 🎯 Research Pillar Strategy

Alex Agent uses a sophisticated **"Broad Pillars, Not Narrow Searches"** approach to content discovery.

Instead of searching for specific events ("Did X company get hacked?"), it searches for broad themes ("Corporate Resilience", "Tech Culture", "Hacker Economy") ensuring you **always have relevant content**.

### Research Pillars by Platform

**📊 LinkedIn** - "Holistic Leader"
- **Human OS in High-Tech**: Burnout, mental health, work culture, impostor syndrome
- **C-Suite Perspective**: ROI of security, compliance, business impact, budget decisions
- **Next Gen**: Career development, mentorship, education gaps, future of roles

**🐦 Twitter/X** - "Pulse & Edge"
- **Hacker Economy**: Ransomware, zero-days, threat intelligence, attack techniques
- **Hyped vs Reality**: Cut through vendor BS, buzzword detection, pragmatic engineering
- **Builder's Journey**: Building in public, creator economy, side projects

**📘 Facebook (Rusim BeHitech)** - "Cultural Insider"
- **Culture Clash**: Soviet/Ukraine background meets Israeli innovation culture
- **Golden Handcuffs**: Tech salaries, lifestyle, high-tech bubble realities

**😂 Facebook (Rusim al Rusim)** - "Everyday Chaos"
- **Israeli Survival Guide**: Bureaucracy, daily life friction, customer service nightmares
- **Family Inc**: Parenting chaos, marriage dynamics, holiday stress, relatable humor

Each pillar contains dozens of keywords that the research engine tracks across multiple sources (Hacker News, Reddit, TechCrunch, LinkedIn Trending).

**See RESEARCH_PILLARS.md for complete strategy documentation.**

---

## 🏗️ Architecture

```
alex_agent/
├── knowledge_base/      # Your persona and memories (vector DB + structured data)
├── input_processors/    # Handle text, files, audio, external sources
├── research_engine/     # Daily research and trend analysis
├── content_generators/  # Platform-specific content creation (Claude API)
├── posting_agents/      # API integrations for auto-posting
├── scheduler/           # Daily automation and orchestration
└── config/              # Configuration and API keys
```

## 🚀 Quick Start

### 1. Installation

```bash
# Clone the repository
git clone https://github.com/raifalex/Pizdezparavoza.git
cd Pizdezparavoza

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

```bash
# Copy environment template
cp alex_agent/config/.env.template alex_agent/config/.env

# Edit .env and add your API keys
nano alex_agent/config/.env
```

**Required API Keys:**
- `ANTHROPIC_API_KEY` - For Claude AI (content generation)
- `TWITTER_API_KEY`, `TWITTER_API_SECRET`, etc. - For Twitter/X posting
- `LINKEDIN_ACCESS_TOKEN` - For LinkedIn posting
- `FACEBOOK_ACCESS_TOKEN` - For Facebook posting

**Optional:**
- `OPENAI_API_KEY` - For audio transcription (Whisper)

### 3. Feed Your Persona

**Option A: Use Pre-configured Persona (Fastest)**

If the default persona fits (cybersecurity leader, Soviet/Ukraine background, Israeli resident):

```bash
python initialize_alex_persona.py
```

This initializes a complete persona with professional background, cultural context, expertise, and personality.

**Option B: Customize Your Own Persona**

Teach Alex Agent about yourself:

```bash
# Feed text directly
python alex_agent.py feed "I'm a tech entrepreneur passionate about AI ethics. I've been coding for 15 years and love sharing insights about leadership and innovation."

# Feed from files (PDF, DOCX, TXT)
python alex_agent.py feed-file path/to/your/bio.pdf --category professional_background

# Feed structured profile data
python -c "
from alex_agent.knowledge_base.persona import AlexPersona
from alex_agent.input_processors.processor import InputProcessor

persona = AlexPersona()
processor = InputProcessor(persona)

profile = {
    'biography': 'Your bio here',
    'interests': ['AI', 'Technology', 'Leadership'],
    'expertise_areas': ['Machine Learning', 'Python', 'Business Strategy'],
    'personality_traits': ['analytical', 'innovative', 'thoughtful'],
    'values': ['integrity', 'continuous learning', 'innovation']
}

processor.process_structured_profile(profile)
print('Profile updated!')
"
```

### 4. Test Content Generation

Generate content without posting (for review):

```bash
python alex_agent.py generate
```

This creates preview content in `data/preview_content/`

### 5. Run Test Workflow

Test the entire workflow once:

```bash
python alex_agent.py test
```

### 6. Run in Production Mode

Start the automated daily scheduler:

```bash
python alex_agent.py run
```

This will:
- Run morning research at 06:00 UTC
- Post to LinkedIn at configured times
- Post to Twitter at configured times
- Post to Facebook at configured times

## 📖 Usage Guide

### Feed Information About Yourself

The more Alex Agent knows about you, the better content it creates.

#### Text Input
```bash
python alex_agent.py feed "Your information here" --category expertise
```

Categories: `general`, `professional_background`, `expertise`, `interests`, `opinions`, `experiences`

#### File Upload
```bash
# PDF documents
python alex_agent.py feed-file resume.pdf --category professional_background

# Text files
python alex_agent.py feed-file blog_post.txt --category writing_samples

# Word documents
python alex_agent.py feed-file bio.docx --category biography
```

#### Audio/Podcast Transcription
```python
from alex_agent.input_processors.processor import InputProcessor
from alex_agent.knowledge_base.persona import AlexPersona

persona = AlexPersona()
processor = InputProcessor(persona)

# Transcribe and add to knowledge base
processor.process_audio("path/to/podcast.mp3", category="podcast")
```

### Check System Status

```bash
python alex_agent.py status
```

Shows:
- Knowledge base statistics
- Persona summary
- API configuration status

### Customize Content Schedule

Edit `alex_agent/config/config.yaml`:

```yaml
content:
  post_times:
    linkedin: ["09:00", "14:00"]     # Your preferred times (UTC)
    twitter: ["08:00", "13:00", "18:00"]
    facebook: ["20:00"]
```

### Customize Content Style

Edit `alex_agent/config/config.yaml`:

```yaml
profile:
  tone:
    linkedin: "professional, insightful, thought-provoking"
    twitter: "witty, authoritative, punchy"
    facebook: "hilarious, relatable, fun"
```

## 🛠️ Advanced Features

### Add Custom Research Sources

Extend the research engine to include your specific sources:

```python
# In alex_agent/research_engine/researcher.py
def _research_custom_source(self) -> List[Dict]:
    # Your custom scraping logic
    pass
```

### Manual Content Generation

```python
from alex_agent.content_generators.generator import ContentGenerator
from alex_agent.knowledge_base.persona import AlexPersona

persona = AlexPersona()
generator = ContentGenerator(persona)

# Generate LinkedIn post on specific topic
post = generator.generate_linkedin_post(
    topic="The future of AI in healthcare",
    research_context="Recent FDA approval of AI diagnostic tool"
)

print(post['content'])
```

### Batch Processing

```python
from alex_agent.input_processors.processor import InputProcessor
from alex_agent.knowledge_base.persona import AlexPersona

persona = AlexPersona()
processor = InputProcessor(persona)

# Process multiple items
items = [
    {"type": "text", "content": "Info 1", "category": "expertise"},
    {"type": "file", "path": "doc.pdf", "category": "background"},
]

results = processor.process_batch(items)
```

## 📊 Content Strategy

### LinkedIn Formula (Maximum Engagement)
1. **Hook** - Surprising stat or bold statement
2. **Insight** - Unique perspective from your experience
3. **Value** - Actionable takeaway
4. **CTA** - Question to drive comments

### Twitter Formula (Authority Building)
1. **Power words** - Strong, confident statements
2. **Counterintuitive insights** - Challenge conventional thinking
3. **Strategic brevity** - Every word counts
4. **Engagement hooks** - Questions, polls, threads

### Facebook Formula (Viral Humor)
1. **Relatable setup** - Universal experiences
2. **Unexpected twist** - Subvert expectations
3. **Punchline** - Deliver the laugh
4. **Emoji usage** - Enhance emotional impact

## 🔒 Privacy & Security

- **Local Storage**: All knowledge base data stored locally in `data/`
- **API Keys**: Never committed to version control (`.env` file)
- **Content Review**: Enable manual review mode in config
- **Data Export**: Your data is always exportable (JSON format)

## 📁 File Structure

```
Pizdezparavoza/
├── alex_agent/
│   ├── knowledge_base/
│   │   └── persona.py              # Core persona system
│   ├── input_processors/
│   │   └── processor.py            # Input handling
│   ├── research_engine/
│   │   └── researcher.py           # Daily research
│   ├── content_generators/
│   │   └── generator.py            # Content creation
│   ├── posting_agents/
│   │   └── poster.py               # Platform posting
│   ├── scheduler/
│   │   └── daily_scheduler.py     # Automation
│   └── config/
│       ├── config.yaml             # Main configuration
│       └── .env                    # API keys (not in git)
├── data/
│   ├── alex_persona.json           # Structured persona data
│   ├── chroma_db/                  # Vector database
│   ├── generated_content/          # All generated posts
│   ├── plans/                      # Daily content plans
│   └── preview_content/            # Draft previews
├── logs/
│   └── posts_YYYYMMDD.json        # Posting history
├── alex_agent.py                   # Main CLI entry point
├── requirements.txt                # Python dependencies
├── CLAUDE.md                       # AI assistant guide
└── README.md                       # This file
```

## 🤝 Contributing

This is a personal project, but suggestions and improvements are welcome!

1. Fork the repository
2. Create your feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## 📝 License

MIT License - Feel free to use and modify for your own needs.

## 🙏 Acknowledgments

- **Claude API** by Anthropic - Powers the content generation
- **ChromaDB** - Vector database for semantic search
- **Sentence Transformers** - Text embeddings
- **Tweepy** - Twitter API wrapper
- **Rich** - Beautiful terminal output

## 🐛 Troubleshooting

### "No API key found"
- Make sure `.env` file exists in `alex_agent/config/`
- Check that API keys are correctly formatted

### "Failed to post to [platform]"
- Verify API credentials are valid
- Check platform API rate limits
- Review error logs in `logs/`

### "Knowledge base empty"
- Feed information using `python alex_agent.py feed`
- Check that files are being processed correctly

### Content quality issues
- Feed more information about yourself
- Adjust tone settings in `config.yaml`
- Review and provide feedback (future feature)

## 📞 Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check existing documentation
- Review logs for error details

---

**Made with ❤️ and 🤖 by Alex**

*Let AI amplify your voice across social media!*
