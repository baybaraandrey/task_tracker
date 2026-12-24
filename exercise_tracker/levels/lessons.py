"""Reviewed practice prompts. Solves select context, never answer a challenge."""
import re
import sqlalchemy as sa

from .metadata import clean, digest, inputs
from .research import ITEMS
from .schema import table

VERSION = "lessons-v2"
INTERESTS = {"cnc": "CNC and motion control", "circuits": "Circuits", "marine": "Marine systems",
             "machining": "Machining", "math": "General mathematics"}
preferences = table("lesson_preferences", sa.Column("learner", sa.ForeignKey("practice_settings.id"), primary_key=True),
                    sa.Column("interest", sa.Text, nullable=False))
edits = table("lesson_content", sa.Column("chapter_id", sa.ForeignKey("chapter.id", ondelete="CASCADE"), primary_key=True),
              sa.Column("section", sa.Text, primary_key=True), sa.Column("interest", sa.Text, primary_key=True),
              sa.Column("fingerprint", sa.Text, primary_key=True), sa.Column("content", sa.JSON, nullable=False))
milestones = table("practice_milestone", sa.Column("level", sa.Integer, primary_key=True),
                   sa.Column("earned_at", sa.DateTime, nullable=False))

FIELDS = {"title": "Headline", "skill": "Skill", "prerequisite": "Prerequisite", "contrast": "Concept contrast",
          "error": "Common error", "challenge": "Challenge", "hint": "Hint", "worked": "Worked check",
          "use": "Practical use"}


def reviewed(form):
    if form.get("reviewed") != "yes" or form.get("benchmark") not in ("", *ITEMS):
        raise ValueError("Review the mathematical claims and choose an available benchmark.")
    result = {key: clean(form.get(key), 600) for key in FIELDS}
    if any(re.search(r"percentile|better than|top \d|TIMSS|Pew Research|you (mastered|improved|excelled)",
                     value, re.I) for value in result.values()):
        raise ValueError("Keep learner claims, ranks and published comparisons outside the lesson.")
    return dict(result, benchmark=form["benchmark"])


def lesson(title, skill, prerequisite, contrast, error, challenge, hint, worked, use, benchmark=""):
    return dict(title=title, skill=skill, prerequisite=prerequisite, contrast=contrast,
                error=error, challenge=challenge, hint=hint, worked=worked, use=use, benchmark=benchmark)


RATES = {
    "cnc": ("Try it on logged CNC data", "Two encoder readings differ by 0.20 mm over 2 ms. That’s 100 mm/s, or 6,000 mm/min. Is that the exact midpoint speed? What other readings would you want?",
            "Compare 10 ms, 5 ms and 2 ms windows around one timestamp in a saved position log. What happens if an endpoint changes by one encoder count?",
            "One count changes the rate by the count distance divided by the window duration. Shorter windows amplify this effect."),
    "circuits": ("Try a voltage trace", "A logged voltage rises from 1 to 3 V in 2 s. Must the slope at the midpoint be 1 V/s?",
                 "Compare shorter intervals on the same recorded trace.", "A curved trace can have different midpoint and average slopes."),
    "marine": ("Try a tide record", "A tide gauge rises 0.6 m in 600 s. Must it be rising at 1 mm/s halfway through?",
               "Compare shorter intervals on a saved tide record.", "The average is 1 mm/s, but waves can change the midpoint rate."),
    "machining": ("Try a saved feed trace", "A tool travels 3 mm in 0.5 s. Must its speed at the midpoint be 6 mm/s?",
                  "Compare adjacent intervals in the position log.", "Even for forward motion, the midpoint speed can differ from 6 mm/s."),
    "math": ("Try a secant", "For f(t) = t³ on [0, 2], is the midpoint slope equal to the average slope?",
             "Use this as a model of displacement in metres over time in seconds.", "The average is 4 m/s and the derivative at t = 1 is 3 m/s."),
}


def rates(interest, pair):
    label, question, use, check = RATES[interest]
    card = lesson("When does an oscillating curve have a tangent?" if pair else "Does an average rate give the midpoint slope?",
                  "Derivative from the limit definition", "Difference quotients",
                  "In 2.7-53 and 2.7-54, one extra factor of x changes the answer. Both curves reach the origin. Only one has a tangent there. Can you explain why without a differentiation rule?"
                  if pair else "An interval gives a secant slope. A tangent depends on what happens as the interval shrinks.",
                  "A bounded quotient need not converge.", question, "Could the trace speed up and slow down between the readings?",
                  "The calculation gives the interval average. Motion can vary inside the interval. " + check +
                  " Finite readings cannot prove a mathematical limit.", use, "MA33214" if pair else "MA23206")
    card["label"] = label
    if pair:
        card["reasoning"] = ("After dividing by h, the quotients are sin(1/h) and h sin(1/h). "
                             "Take h = 1/(π/2 + 2πn) and h = 1/(3π/2 + 2πn). Both tend to zero, but the first quotient gives +1 and −1 respectively. "
                             "Those different limits prove divergence. Boundedness alone would not. The second quotient has magnitude at most |h|, so it tends to zero and gives a horizontal tangent.")
    return card


EXAMPLES = {
    "basic-integration": lesson("How much water passed through the pump?", "Accumulation", "Area under a graph",
        "A final flow rate describes one instant. Delivered volume depends on the whole interval.",
        "Using the final rate for the whole run assumes constant flow.",
        "Flow rises linearly from 2 to 4 L/s over 10 s. How many litres pass through?",
        "Find the trapezoid’s average height.", "The average is (2 + 4)/2 = 3 L/s, giving 30 L. Multiplying by 4 gives 40 L and overcounts the ramp.",
        "Check a tank log, then reverse the calculation. Which final rate would give 30 L?"),
    "first-order-linear-ode": lesson("Will the capacitor fall below 2 V?", "First-order linear equations", "Exponential decay",
        "The equation gives the shape of the decay. The starting voltage fixes the integration constant.",
        "The time constant is not the time to reach zero.",
        "An ideal capacitor starts at 5 V. After one discharge time constant, is it above or below 2 V?",
        "Substitute t = τ into V(t) = C exp(−t/τ).", "V(0) = C = 5 V. At τ the voltage is 5/e ≈ 1.84 V, below 2 V.",
        "Compare your prediction with a saved discharge trace at one time constant."),
    "equilibrium": lesson("Which support carries more load?", "Static equilibrium", "Force and moment balance",
        "A moving load changes the reaction split while the total force remains fixed.",
        "Equal reactions require symmetric loading here.",
        "On a simply supported beam of negligible weight, move a 600 N carriage from midspan to one quarter of the span from the left. Which reaction increases?",
        "Take moments about the left support.", "The right reaction times the span equals 600 N times a quarter span. Right is 150 N and left rises from 300 to 450 N.",
        "Check a simplified gantry model by adding both reactions."),
    "torsion": lesson("How much does a thicker shaft reduce stress?", "Torsion", "Polar moment of area",
        "Increasing diameter changes both the outer radius and the polar moment.", "Area alone misses the radius in the stress equation.",
        "Torque stays fixed. What happens to maximum shear stress when a solid circular shaft diameter increases by 10%?",
        "Use τ = Tr/J and J proportional to d⁴.", "For ideal elastic torsion, stress scales as 1/d³. The ratio is 1/1.1³ ≈ 0.751, about 25% lower.",
        "Compare two shaft sizes in an offline model, ignoring stress concentrations."),
    "infinity": lesson("Which terms survive at infinity?", "Limits at infinity", "Powers of x",
        "A ratio can settle to a finite value even while both terms grow.", "Infinity is not a number to substitute.",
        "Where does (3x² + 1)/(2x² + x) settle as x grows?", "Divide through by x².",
        "The ratio becomes (3 + 1/x²)/(2 + 1/x), which tends to 3/2.",
        "Estimate the limiting gain in a simplified sensor model.", "MA33007"),
    "continuity": lesson("Does the trace meet its marked value?", "Continuity", "Two-sided limits",
        "A single assigned value need not match nearby readings.", "Checking only one side can miss a jump.",
        "Two sides approach 3 V. A recorded point is 4 V. Is this idealized trace continuous?",
        "Compare the limit with the assigned value.", "No. The limit is 3 V and the point is 4 V.",
        "Flag a single inconsistent sample in an offline sensor log.", "MA33214"),
    "graph": lesson("Can a positive signal have a negative derivative?", "Sign of the derivative", "Graph slopes",
        "Height and slope answer different questions.", "A positive reading need not be rising.",
        "A straight trace falls from 5 V to 3 V in 2 s. What is the sign of its derivative?",
        "Follow the graph from left to right.", "The slope is (3 − 5)/2 = −1 V/s even though both readings are positive.",
        "Find falling intervals in a recorded signal.", "MA23206"),
}


def build(chapter, section, metadata, solved, interest):
    title = chapter["title"].lower()
    stewart = ("stewart" in chapter["author"].lower() and "calculus" in chapter["book"].lower()
               and chapter["edition"] == "7" and section.split(".")[0] == chapter["number"])
    skill = metadata["skills"][0]
    if stewart and section == "2.7":
        return rates(interest, {"2.7-53", "2.7-54"} <= solved)
    if stewart and section in ("2.5", "2.6", "2.8", "9.5"):
        skill = {"2.5": "continuity", "2.6": "infinity", "2.8": "graph", "9.5": "first-order-linear-ode"}[section]
    elif "limits at infinity" in title:
        skill = "infinity"
    elif "continuity" in title:
        skill = "continuity"
    elif "statics" in chapter["book"].lower():
        skill = "equilibrium"
    elif skill == "differentiation":
        skill = "graph"
    if skill in EXAMPLES:
        card = EXAMPLES[skill]
        if skill == "basic-integration" and stewart and section == "5.4":
            card = dict(card, use=card["use"] + " Try this reverse check alongside Stewart §5.4.")
        return card
    name = section or chapter["title"] or "this chapter"
    if interest != "math":
        label, question, use, check = RATES[interest]
        return lesson(f"Can you check a measurement alongside {name}?", skill, "Average rates",
                      metadata["objective"], "One interval cannot determine an instantaneous rate.",
                      question, "Divide the change by the length of the interval.",
                      "The readings determine an average only. " + check, use)
    return lesson(f"How can you check your result for {name}?", skill, ", ".join(metadata["prerequisites"]) or "Identify givens",
                  metadata["objective"], "Repeating the same arithmetic can repeat the same error.",
                  "Try a units check. At a constant 2 m/s, how far does a sensor move in 4 s?",
                  "Which product has units of distance?", "2 m/s × 4 s = 8 m. Dividing by 4 s would give acceleration units.",
                  metadata["application"])


def fingerprint(chapter, base):
    return digest([VERSION, inputs(chapter), chapter["author"], base])
