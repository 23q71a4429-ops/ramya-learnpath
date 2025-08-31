from flask import Flask, jsonify, request, render_template
import json
from pathlib import Path
import re

app = Flask(__name__)

CATALOG_PATH = Path("static/data/catalog.json")

def load_catalog():
    if CATALOG_PATH.exists():
        with open(CATALOG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "domains": {},
        "platforms": [],
        "certifications": []
    }

def filter_by_level(items, level):
    order = {"beginner": 1, "intermediate": 2, "advanced": 3}
    if not items:
        return []
    lvl = order.get(level, 1)
    # Keep items up to the user level (and one level above if few results)
    filtered = [x for x in items if order.get(x.get("level","beginner"),1) <= lvl]
    if len(filtered) < 5:
        filtered = items[:5]
    return filtered

def craft_checkpoints(duration_months, domain):
    # Domain-specific milestone scaffolding
    d = max(1, duration_months)
    
    # Domain-specific checkpoints
    domain_checkpoints = {
        "web development": [
            {"title":"HTML/CSS Fundamentals", "when": "Week 1-2", "goal":"Master HTML5 semantics and CSS layout techniques including Flexbox and Grid."},
            {"title":"JavaScript Basics", "when": "Week 3-4", "goal":"Learn JavaScript fundamentals, DOM manipulation, and basic ES6 features."},
            {"title":"Frontend Framework", "when": f"Week 5-{8 if d>=3 else 6}", "goal":"Build projects with React/Vue/Angular and understand component architecture."},
            {"title":"Backend Development", "when": f"Week {7 if d<4 else 9}-{10 if d<4 else 14}", "goal":"Learn Node.js, Express, and database integration (SQL/NoSQL)."},
            {"title":"Full Stack Project", "when": "Final Weeks", "goal":"Complete a full-stack application with authentication and deployment."}
        ],
        "data science": [
            {"title":"Python for Data Science", "when": "Week 1-2", "goal":"Master Python fundamentals, NumPy, Pandas, and data manipulation."},
            {"title":"Data Visualization", "when": "Week 3-4", "goal":"Learn Matplotlib, Seaborn, and Plotly for effective data storytelling."},
            {"title":"Statistics & ML Foundations", "when": f"Week 5-{8 if d>=3 else 6}", "goal":"Understand statistical concepts and introductory machine learning algorithms."},
            {"title":"Advanced ML & Model Building", "when": f"Week {7 if d<4 else 9}-{10 if d<4 else 14}", "goal":"Build and evaluate ML models using Scikit-learn and TensorFlow/PyTorch."},
            {"title":"Capstone Project", "when": "Final Weeks", "goal":"Complete an end-to-end data science project with real-world dataset."}
        ],
        "cybersecurity": [
            {"title":"Networking Fundamentals", "when": "Week 1-2", "goal":"Understand TCP/IP, network protocols, and infrastructure components."},
            {"title":"Security Principles", "when": "Week 3-4", "goal":"Learn CIA triad, encryption, authentication, and authorization mechanisms."},
            {"title":"Vulnerability Assessment", "when": f"Week 5-{8 if d>=3 else 6}", "goal":"Master scanning techniques, penetration testing basics, and tools like Nmap."},
            {"title":"Defensive Security", "when": f"Week {7 if d<4 else 9}-{10 if d<4 else 14}", "goal":"Implement security controls, firewalls, and intrusion detection systems."},
            {"title":"Incident Response", "when": "Final Weeks", "goal":"Develop incident handling procedures and complete a security simulation."}
        ],
        "mobile development": [
            {"title":"Platform Fundamentals", "when": "Week 1-2", "goal":"Choose iOS (Swift) or Android (Kotlin/Java) and learn language basics."},
            {"title":"UI Development", "when": "Week 3-4", "goal":"Master UI components, layouts, and responsive design for mobile."},
            {"title":"App Architecture", "when": f"Week 5-{8 if d>=3 else 6}", "goal":"Understand MVC/MVVM patterns, data persistence, and state management."},
            {"title":"API Integration", "when": f"Week {7 if d<4 else 9}-{10 if d<4 else 14}", "goal":"Connect to RESTful APIs, handle JSON, and implement authentication."},
            {"title":"Publish Ready App", "when": "Final Weeks", "goal":"Polish an app, implement testing, and prepare for store submission."}
        ],
        "cloud computing": [
            {"title":"Cloud Concepts", "when": "Week 1-2", "goal":"Understand cloud service models (IaaS, PaaS, SaaS) and deployment types."},
            {"title":"Core Services", "when": "Week 3-4", "goal":"Learn compute, storage, database, and networking services on AWS/Azure/GCP."},
            {"title":"Architecture & Security", "when": f"Week 5-{8 if d>=3 else 6}", "goal":"Design scalable architectures and implement security best practices."},
            {"title":"DevOps & Automation", "when": f"Week {7 if d<4 else 9}-{10 if d<4 else 14}", "goal":"Master CI/CD, infrastructure as code, and containerization."},
            {"title":"Solution Implementation", "when": "Final Weeks", "goal":"Design and deploy a complete cloud solution for a business problem."}
        ],
        "ai and machine learning": [
            {"title":"Math Foundations", "when": "Week 1-2", "goal":"Refresh linear algebra, calculus, and statistics needed for ML."},
            {"title":"ML Algorithms", "when": "Week 3-4", "goal":"Understand supervised, unsupervised learning and basic algorithms."},
            {"title":"Deep Learning", "when": f"Week 5-{8 if d>=3 else 6}", "goal":"Learn neural networks, CNNs, RNNs using TensorFlow/PyTorch."},
            {"title":"Specialized AI", "when": f"Week {7 if d<4 else 9}-{10 if d<4 else 14}", "goal":"Explore NLP, computer vision, or reinforcement learning."},
            {"title":"AI Project", "when": "Final Weeks", "goal":"Build and deploy an intelligent system solving real-world problems."}
        ],
        "devops": [
            {"title":"Linux & Scripting", "when": "Week 1-2", "goal":"Master Linux command line, shell scripting, and system basics."},
            {"title":"Version Control & CI/CD", "when": "Week 3-4", "goal":"Learn Git, GitHub Actions, Jenkins, or GitLab CI."},
            {"title":"Containers & Orchestration", "when": f"Week 5-{8 if d>=3 else 6}", "goal":"Master Docker, Kubernetes, and container management."},
            {"title":"Infrastructure as Code", "when": f"Week {7 if d<4 else 9}-{10 if d<4 else 14}", "goal":"Implement Terraform, Ansible, or CloudFormation."},
            {"title":"Monitoring & Logging", "when": "Final Weeks", "goal":"Set up monitoring with Prometheus/Grafana and logging with ELK stack."}
        ],
        "ui/ux design": [
            {"title":"Design Principles", "when": "Week 1-2", "goal":"Learn color theory, typography, layout, and visual hierarchy."},
            {"title":"Research & Wireframing", "when": "Week 3-4", "goal":"Master user research, personas, journey maps, and low-fi prototypes."},
            {"title":"Prototyping Tools", "when": f"Week 5-{8 if d>=3 else 6}", "goal":"Become proficient with Figma, Adobe XD, or Sketch."},
            {"title":"Interaction Design", "when": f"Week {7 if d<4 else 9}-{10 if d<4 else 14}", "goal":"Design micro-interactions, animations, and responsive layouts."},
            {"title":"Portfolio Project", "when": "Final Weeks", "goal":"Complete a case study with research, design process, and final UI."}
        ],
        "blockchain": [
            {"title":"Blockchain Fundamentals", "when": "Week 1-2", "goal":"Understand distributed ledger technology, cryptography, and consensus."},
            {"title":"Smart Contracts", "when": "Week 3-4", "goal":"Learn Solidity and build basic smart contracts on Ethereum."},
            {"title":"DApp Development", "when": f"Week 5-{8 if d>=3 else 6}", "goal":"Build decentralized applications with Web3.js and Truffle."},
            {"title":"Advanced Concepts", "when": f"Week {7 if d<4 else 9}-{10 if d<4 else 14}", "goal":"Explore DeFi, NFTs, scaling solutions, and alternative blockchains."},
            {"title":"Blockchain Project", "when": "Final Weeks", "goal":"Develop a complete DApp with frontend, smart contracts, and testing."}
        ],
        "game development": [
            {"title":"Game Design Fundamentals", "when": "Week 1-2", "goal":"Learn game mechanics, storytelling, and player psychology."},
            {"title":"Game Engine Basics", "when": "Week 3-4", "goal":"Master Unity or Unreal Engine interface and basic functionality."},
            {"title":"Programming & Scripting", "when": f"Week 5-{8 if d>=3 else 6}", "goal":"Learn C# (Unity) or C++ (Unreal) for game logic implementation."},
            {"title":"Assets & Animation", "when": f"Week {7 if d<4 else 9}-{10 if d<4 else 14}", "goal":"Create 3D models, textures, and implement animations."},
            {"title":"Complete Game Project", "when": "Final Weeks", "goal":"Develop, test, and package a complete game with multiple levels."}
        ]
    }
    
    return domain_checkpoints.get(domain, [
        {"title":"Foundation", "when": "Week 1–2", "goal":"Master basics & syntax; set up environment."},
        {"title":"Core Skills", "when": f"Week 3–{6 if d>=3 else 4}", "goal":"Complete key courses + 1 mini project."},
        {"title":"Build Projects", "when": "Midway", "goal":"Finish 2 hands-on projects; write notes & reflections."},
        {"title":"Specialize", "when": "Later", "goal":"Pick a subtopic; do 1 capstone aligned to your goal."},
        {"title":"Polish & Apply", "when": "Final 2–3 weeks", "goal":"Documentation, portfolio, mock interviews, apply to internships/certs."}
    ])

def estimate_duration(goal_text):
    # Very lightweight heuristic: look for "X month(s)"
    m = re.search(r"(\d+)\s*month", goal_text.lower())
    if m:
        return min(12, max(1, int(m.group(1))))
    # Defaults by ambition
    if "full-stack" in goal_text.lower():
        return 6
    if "data" in goal_text.lower():
        return 4
    return 3

def pick_platforms(catalog, domain):
    plats = catalog.get("platforms", [])
    # prefer platforms that list the target domain
    prioritized = [p for p in plats if domain.lower() in [x.lower() for x in p.get("focus", [])]]
    if not prioritized:
        return plats[:4]
    return prioritized[:4]

def pick_certs(catalog, domain, level):
    certs = catalog.get("certifications", [])
    # match by domain and level suitability
    candidates = []
    for c in certs:
        if domain.lower() in [x.lower() for x in c.get("domains", [])]:
            if level in c.get("levels", ["beginner","intermediate","advanced"]):
                candidates.append(c)
    if not candidates:
        candidates = [c for c in certs if level in c.get("levels", [])][:3]
    return candidates[:3]

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/catalog")
def api_catalog():
    return jsonify(load_catalog())

@app.route("/api/generate", methods=["POST"])
def api_generate():
    payload = request.get_json(force=True)
    level = (payload.get("level") or "beginner").lower()
    domain = (payload.get("domain") or "web development").lower()
    goal   = payload.get("goal") or "Become job-ready"

    catalog = load_catalog()
    domains = catalog.get("domains", {})
    domain_data = domains.get(domain) or domains.get(domain.title()) or {}

    # Fallback when domain not found
    courses   = filter_by_level(domain_data.get("courses", []), level) or []
    projects  = filter_by_level(domain_data.get("projects", []), level) or []
    tutorials = filter_by_level(domain_data.get("tutorials", []), level) or []

    duration = estimate_duration(goal)
    checkpoints = craft_checkpoints(duration, domain)
    platforms = pick_platforms(catalog, domain)
    certs = pick_certs(catalog, domain, level)

    # Lightweight weekly schedule sketch
    weekly_hours = 8 if level == "beginner" else (10 if level == "intermediate" else 12)
    weeks = max(4, duration * 4)
    schedule = {
        "duration_months": duration,
        "weeks": weeks,
        "weekly_hours": weekly_hours,
        "breakdown": [
            {"activity":"Courses", "hours": round(weekly_hours*0.45)},
            {"activity":"Projects", "hours": round(weekly_hours*0.35)},
            {"activity":"Reading/Tutorials", "hours": round(weekly_hours*0.15)},
            {"activity":"Reflection/Portfolio", "hours": round(weekly_hours*0.05)}
        ]
    }

    plan = {
        "meta": {
            "level": level,
            "domain": domain,
            "goal": goal,
            "generated_with": "Rule-based heuristic (no external API key needed)"
        },
        "courses": courses,
        "projects": projects,
        "tutorials": tutorials,
        "checkpoints": checkpoints,
        "internships_certifications": certs,
        "platforms": platforms,
        "schedule": schedule
    }
    return jsonify(plan)

if __name__ == "__main__":
    app.run(debug=True)