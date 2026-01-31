from survey.questions import scales

info_statements = {
    "ids": [
        "pre_info_1",
        "pre_info_2",
        "pre_info_3",
        "pre_info_4",
        "pre_info_5",
    ],
    "text": [
        "You have read, seen, or heard information on disaster risks in the last 12 months",
        "You feel well-informed about disaster risks that could affect you",
        "You trust information from public authorities and emergency services on disaster risks in the area where you live",
        "It is easy to find information from public authorities and emergency services on disaster risks in the area where you live",
        "You know where to find information on disaster risks when travelling to another state or country",
    ],
    "scale": scales.LIKERT,
}

prep_statements = {
    "ids": [
        "pre_prep_1",
        "pre_prep_2",
        "pre_prep_3",
        "pre_prep_4",
        "pre_prep_5",
        "pre_prep_6",
        "pre_prep_7",
        "pre_prep_8",
        "pre_prep_9",
    ],
    "text": [
        "By preparing for a disaster or emergencies, you will be able to better cope with the situation",
        "You feel you are well prepared for disasters or emergencies that may happen in the area where you live",
        "You do not have the time or financial resources to prepare for disasters or emergencies",
        "It is easy to find information on how to prepare for disasters or emergencies from public authorities and emergency services in your country",
        "You need more information to be able to prepare for disasters or emergencies",
        "You know how emergency services will alert you in the event of a disaster",
        "You know what to do in the event of a disaster",
        "Your employer or school encourages you to take training or prepare for disasters or emergencies",
        "Emergency services or authorities encourage you to take training or prepare for disasters or emergencies",
    ],
    "scale": scales.LIKERT,
}

gender = {
    "id": "pre_gender",
    "scale": [
        "Woman",
        "Man",
        "Nonbinary",
        "Prefer not to disclose",
        "Prefer to self-describe",
    ],
    "other_label": "Prefer to self-describe",
}

age = {
    "id": "pre_age",
    "scale": ["18-19", "20-29", "30-39", "40-49", "50-59", "60-69", "70-79", "80+"],
}

education = {
    "id": "pre_education",
    "scale": [
        "Less than a high school diploma",
        "High school degree or diploma",
        "Associate degree",
        "Some college, no degree",
        "Bachelor's degree",
        "Master's degree",
        "Postgraduate work/degree or professional degree",
    ],
}


ethnicity = {
    "id": "pre_ethnicity",
    "scale": [
        "American Indian or Alaska Native",
        "Asian",
        "Black or African American",
        "Hispanic or Latino",
        "Pacific Islander",
        "White",
        "Other",
        "Prefer not to answer",
    ],
    "other_label": "Other",
}

disability = {
    "id": "pre_disability",
    "scale": ["Yes", "No"],
}

home = {
    "id": "pre_home",
    "scale": [
        "Own",
        "Rent",
        "Other",
    ],
    "other_label": "Other",
}


marital = {
    "id": "pre_marital",
    "scale": ["Married", "Widowed", "Divorced", "In a Relationship", "Single"],
}

income = {
    "id": "pre_income",
    "scale": [
        "$0 to $19,999",
        "$20,000-$49,999",
        "$50,000-$89,999",
        "$90,000-$129,999",
        "$130,000-$149,000",
        "$150,000+",
        "Prefer not to answer",
    ],
}

employment = {
    "id": "pre_employment",
    "scale": [
        "Employed full-time",
        "Employed part-time",
        "Temporary unemployed",
        "Permanently unemployed",
        "Retired",
        "Student",
        "Unemployed",
        "Other",
    ],
    "other_label": "Other",
}

exposure_options = [
    "Major accidents",
    "Nuclear accidents",
    "Critical infrastructure disruption",
    "Human health emergency",
    "Animal or plant disease outbreak",
    "Floods",
    "Wildfire, forest fires",
    "Geological disasters",
    "Extreme weather events",
    "Terrorist attacks",
    "Cybersecurity threats",
    "Political or geo-political tensions",
    "Mass population displacement in emergencies",
    "Other",
    "Don’t Know",
]
exposure_hints = [
    "e.g., industrial or chemical accidents, oil spills, major transport accidents",
    None,
    "e.g., electricity black-outs, disruption to gas or drinking water, etc.",
    "e.g., a highly contagious disease outbreak",
    None,
    "e.g., river or coastal flood, heavy rain event, etc.",
    None,
    "e.g., landslides, earthquakes, volcanic eruptions, etc.",
    "e.g., violent storms, droughts, heatwaves, cold waves, etc.",
    None,
    "e.g., cyberattacks, cybercrimes, etc.",
    "e.g., civil unrest, social divisions, etc.",
    "e.g., sudden influx of refugees due to conflicts in neighbouring countries",
    None,
    None,
]
country_checks = {
    "id": "pre_country_checks",
    "scale": exposure_options,
    "other_label": "Other",
}
personal_checks = {
    "id": "pre_personal_checks",
    "scale": exposure_options,
    "other_label": "Other",
}
exp_checks = {
    "id": "pre_experience",
    "scale": [
        "Yes, major accidents (e.g., industrial or chemical accidents, oil spills, major transport accidents)",
        "Yes, nuclear accidents",
        "Yes, critical infrastructure disruption (e.g., electricity black-outs, disruption to gas or drinking water, etc.)",
        "Yes, a human health emergency (e.g., a highly contagious disease outbreak)",
        "Yes, an animal or plant disease outbreak",
        "Yes, floods (e.g., river or coastal flood, heavy rain event, etc.)",
        "Yes, wildfire, forest fires",
        "Yes, geological disasters (e.g., landslides, earthquakes, volcanic eruptions, etc.)",
        "Yes, extreme weather events (violent storms, droughts, heatwaves, cold waves, etc.)",
        "Yes, terrorist attacks",
        "Yes, cybersecurity threats (e.g., cyberattacks, cybercrimes, etc.)",
        "Yes, political or geo-political tensions (e.g., civil unrest, social divisions, etc.)",
        "Yes, mass population displacement in emergencies (e.g., sudden influx of refugees due to conflicts in neighbouring countries)",
        "Yes, other",
        "No, you haven’t experienced any disasters in the past ten years",
        "Don't know",
    ],
    "other_label": "Yes, other",
}

info_checks = {
    "id": "pre_info_checks",
    "scale": [
        "National media",
        "Local or regional media",
        "Social media networks",
        "Emergency management services (e.g., police, firefighters, civil protection)",
        "Local or national authorities or agencies",
        "Family or friends",
        "Your work, your employer, your school, or your educational institution",
        "Civil society organisations, non-profit organisations",
        "Scientists, academic organisations",
        "Other",
        "You are not interested in looking for such information",
        "Don’t know",
    ],
    "other_label": "Other",
}
prep_checks = {
    "id": "pre_prep_checks",
    "scale": [
        "Keep an emergency supply stock/pack of drinks, food",
        "Keep an emergency supply of water for cooking and hygiene",
        "Have a flashlight or candles accessible",
        "Have a battery-powered radio accessible",
        "Keep a home pharmacy for emergencies",
        "Have made sure you have copies of your most important documents, or have stored them safely",
        "Have prepared a grab-bag, in case you need to evacuate rapidly in an emergency",
        "Have signed up for alerts and warnings from emergency services or authorities",
        "Have participated in a training or exercise to learn how to react in an emergency",
        "Got informed on the response plan your city, region, or country has for a disaster or emergency",
        "Agreed with family, friends on how to contact each other in case of an emergency",
        "Discussed common protective measures in your neighbourhood",
        "Have invested in protective measures in your home (e.g., flood-proofed the electricity installation, cleared vegetation to protect against storms or fire)",
        "Other",
        "Don’t know",
    ],
    "other_label": "Other",
}
