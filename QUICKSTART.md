# 🚀 Alex Agent - Quick Start Guide

Get Alex Agent up and running in 10 minutes!

## Step 1: Setup (2 minutes)

```bash
# Run the setup script
./setup.sh

# This will:
# - Create virtual environment (optional)
# - Install all dependencies
# - Create necessary directories
# - Copy .env template
```

## Step 2: Configure API Keys (3 minutes)

Edit the `.env` file and add your API keys:

```bash
nano alex_agent/config/.env
```

**Required:**
- `ANTHROPIC_API_KEY` - Get from https://console.anthropic.com/

**For Auto-Posting (optional for testing):**
- Twitter API keys - https://developer.twitter.com/
- LinkedIn access token - https://www.linkedin.com/developers/
- Facebook access token - https://developers.facebook.com/

## Step 3: Feed Your Persona (2 minutes)

### Option A: Use Pre-configured Alex Persona (Fastest)

If you want to use the pre-configured persona (cybersecurity leader, Soviet/Ukraine background, living in Israel):

```bash
python initialize_alex_persona.py
```

This sets up a complete persona with:
- Professional background (CISO, 15+ years)
- Cultural context (Russian-Israeli)
- Expertise areas (Security, Leadership, Business)
- Personality and values
- Writing style and preferences

### Option B: Customize Your Own Persona

Tell Alex Agent about yourself:

```bash
# Quick bio
python alex_agent.py feed "I'm a tech entrepreneur with 10 years of experience in AI and machine learning. I'm passionate about innovation, leadership, and ethical AI development."

# Add structured profile
python -c "
from alex_agent.knowledge_base.persona import AlexPersona
from alex_agent.input_processors.processor import InputProcessor

persona = AlexPersona()
processor = InputProcessor(persona)

profile = {
    'interests': ['AI', 'Machine Learning', 'Leadership', 'Innovation'],
    'expertise_areas': ['Artificial Intelligence', 'Business Strategy', 'Python'],
    'personality_traits': ['analytical', 'innovative', 'thoughtful'],
    'values': ['integrity', 'continuous learning', 'innovation']
}

processor.process_structured_profile(profile)
print('✓ Profile updated!')
"
```

## Step 4: Test Content Generation (2 minutes)

Generate sample content without posting:

```bash
python alex_agent.py generate
```

This creates:
- LinkedIn post
- Twitter tweet
- Facebook post

Check the output in the terminal!

## Step 5: Check Status (1 minute)

```bash
python alex_agent.py status
```

You should see:
- ✓ Knowledge base populated
- ✓ API keys configured
- ✓ System ready

## Next Steps

### Option A: Test Full Workflow (Recommended)

Run the complete workflow once (research + generate + post):

```bash
python alex_agent.py test
```

This will:
1. Research trending topics
2. Generate content for all platforms
3. Post to social media (if APIs configured)

### Option B: Run Production Mode

Start the automated scheduler:

```bash
python alex_agent.py run
```

This runs continuously and posts according to your schedule in `alex_agent/config/config.yaml`.

**Default Schedule:**
- 06:00 UTC - Morning research
- 09:00 UTC - LinkedIn post
- 08:00, 13:00, 18:00 UTC - Twitter posts
- 20:00 UTC - Facebook post

## Customization

### Change Posting Schedule

Edit `alex_agent/config/config.yaml`:

```yaml
content:
  post_times:
    linkedin: ["09:00", "14:00"]      # Your times (UTC)
    twitter: ["08:00", "13:00", "18:00"]
    facebook: ["20:00"]
```

### Change Content Tone

```yaml
profile:
  tone:
    linkedin: "professional, insightful, thought-provoking"
    twitter: "witty, authoritative, punchy"
    facebook: "hilarious, relatable, fun"
```

### Add More About Yourself

```bash
# From text
python alex_agent.py feed "Additional information..."

# From file
python alex_agent.py feed-file path/to/document.pdf

# From audio (requires OpenAI API key for Whisper)
python -c "
from alex_agent.input_processors.processor import InputProcessor
from alex_agent.knowledge_base.persona import AlexPersona

persona = AlexPersona()
processor = InputProcessor(persona)
processor.process_audio('podcast.mp3', category='podcast')
"
```

## Troubleshooting

### "No API key found"
- Check that `.env` exists in `alex_agent/config/`
- Verify API keys are correct (no quotes needed)

### "Failed to post"
- Verify API credentials are valid
- Check platform API rate limits
- Look at logs in `logs/` directory

### Content quality not good
- Add more information about yourself
- Feed more documents/files
- Adjust tone in config.yaml

## Daily Usage

Once set up, Alex Agent runs automatically!

**Manual Content Creation:**
```bash
# Generate fresh content anytime
python alex_agent.py generate

# Check system status
python alex_agent.py status

# Add new information
python alex_agent.py feed "New information..."
```

## Tips for Best Results

1. **Feed Rich Information**: The more Alex Agent knows about you, the better the content
2. **Include Examples**: Upload your past posts to learn your writing style
3. **Update Regularly**: Add new experiences, opinions, and expertise
4. **Review Generated Content**: Check `data/generated_content/` to see what's being posted
5. **Adjust Settings**: Fine-tune the config file based on results

## Commands Cheat Sheet

```bash
# Setup
./setup.sh                                    # Initial setup

# Feed Data
python alex_agent.py feed "text"              # Add text
python alex_agent.py feed-file file.pdf       # Add file

# Generate & Test
python alex_agent.py generate                 # Generate only
python alex_agent.py test                     # Full test run

# Production
python alex_agent.py run                      # Start scheduler

# Monitoring
python alex_agent.py status                   # Check status
```

## Support

See the full README.md for detailed documentation.

For issues: Check logs in `logs/` directory.

---

**You're all set! Let Alex Agent amplify your voice across social media! 🚀**
