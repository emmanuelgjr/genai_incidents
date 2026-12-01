# V4 judgements, R38 sample (seed 20261130:R38): are LLM10 'Improper Output Handling' + AML.T0050
# 'Command and Scripting Interpreter' right? Both need LLM/agent output reaching an interpreter/sink. W/OK from title.
J = {
    "INC-07513": ("W", "passport photo checker misreads eyes; vision bias, no LLM output sink"),
    "INC-05149": ("W", "automated marketing push backfires; no interpreter"),
    "INC-05014": ("W", "drug-discovery model repurposed to propose toxins; misuse, no output-handling flaw"),
    "INC-07440": ("W", "security robot falls into fountain; physical failure"),
    "INC-04660": ("W", "Bard factual error; misinformation (LLM07), not output handling"),
    "INC-05008": ("W", "Bulli Bai harassment app; no LLM, no interpreter"),
    "INC-05077": ("W", "risk-level computer glitch; no LLM"),
    "INC-01628": ("W", "chatbots offering unlicensed therapy; content harm"),
    "INC-04630": ("W", "robotaxis immobilised; AV failure"),
    "INC-04936": ("W", "Tesla crash; AV failure"),
    "INC-06774": ("W", "IB grading model; statistical model harm"),
    "INC-03601": ("W", "robotaxi collision"),
    "INC-07341": ("W", "Tesla Autopilot crash"),
    "INC-04868": ("W", "chatbot bad advice; harmful content, no downstream sink"),
    "INC-06393": ("W", "employee-monitoring trial; surveillance"),
    "INC-14288": ("W", "lawsuit over addictive design"),
    "INC-00577": ("W", "GPS routing failure"),
    "INC-06331": ("W", "ShotSpotter evidence reliability"),
    "INC-07052": ("W", "passport checker skin-tone bias"),
    "INC-07456": ("W", "Waze routes into wildfires"),
}
