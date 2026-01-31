from survey.questions import scales

usefulness_statements = {
    "ids": [
        "post_usefulness_1",
        "post_usefulness_2",
        "post_usefulness_3",
        "post_usefulness_4",
        "post_usefulness_5",
        "post_usefulness_6",
    ],
    "text": [
        "Using this application would enable me to prepare for hazards more quickly.",
        "Using this application would improve my hazard preparation.",
        "Using this application would make it easier to prepare for hazards.",
        "I would find this application useful for hazard preparation.",
        "I would use this application in the future if it were available in an emergency.",
        "I would recommend this hazard information application to my family, friends, or peers.",
    ],
    "scale": scales.LIKERT_7,
}

ease_of_use_statements = {
    "ids": [
        "post_ease_1",
        "post_ease_2",
        "post_ease_3",
        "post_ease_4",
        "post_ease_5",
    ],
    "text": [
        "Learning to operate PersonalizedHazardPrep would be easy for me.",
        "I would find it easy to get PersonalizedHazardPrep to do what I want it to do.",
        "My interaction with PersonalizedHazardPrep would be clear and understandable.",
        "I would find PersonalizedHazardPrep to be flexible to interact with.",
        "I would find PersonalizedHazardPrep easy to use.",
    ],
    "scale": scales.LIKERT_7,
}

personalization_statements = {
    "ids": [
        "post_personalize_1",
        "post_personalize_2",
        "post_personalize_3",
    ],
    "text": [
        "I noticed that PersonalizedHazardPrep gave me personalized offers.",
        "I noticed that I received tailored information from PersonalizedHazardPrep.",
        "I believe that PersonalizedHazardPrep’s suggestions and information meet my needs",
    ],
    "scale": scales.LIKERT_5,
}

action_statements = {
    "ids": [
        "post_action_1",
        "post_action_2",
        "post_action_3",
        "post_action_4",
        "post_action_5",
    ],
    "text": [
        "The information was easy to understand.",
        "The information was relevant to me.",
        "The information was useful to me for disaster preparedness.",
        "I am confident I know what actions to take after reading this information.",
        "I feel I can trust the hazard preparation information on this application.",
    ],
    "scale": scales.LIKERT_5_INFO,
}
