"""
Plain-language labels and definitions for the terms the dashboard shows.

The data keep IDOC's own codes (admtyp, exit_reason); the pages show the labels here,
the charts show the definitions on hover, and the Definitions page lists all of them.
"""
import textwrap

# ---------------------------------------------------------------- admission types
# keyed by IDOC's admtyp code (viz.ADMTYP_ORDER)
ADMTYP_LABEL = {
    "Court admission": "Court admission",
    "New sentence violator": "New sentence violation",
    "Technical violator": "Technical violation",
    "Other": "Other admission",
}

ADMTYP_DEF = {
    "Court admission": "A person sent to prison directly by a court on a new conviction, "
                       "who was not on mandatory supervised release (MSR) at the time.",
    "New sentence violator": "A person on mandatory supervised release (MSR) who is returned to "
                             "prison because of a new conviction and sentence.",
    "Technical violator": "A person on mandatory supervised release (MSR) who is returned to prison "
                          "for breaking a condition of release (for example a missed check-in, "
                          "curfew or failed drug test), without a new conviction.",
    "Other": "An admission IDOC recorded without one of the three types above "
             "(the type is blank in the source data).",
}

# ---------------------------------------------------------------- exit reasons
MSR = "Release to MSR"
EXPIRATION = "Discharge at sentence expiration"
OTHER_EXIT = "Other exits"

# keyed by the IDOC reason (exits.csv `exit_reason`); "MSR: x" = released to MSR, x = how
EXIT_LABEL = {
    "MSR: Standard release": "Release to MSR - standard",
    "MSR: Johnson Decision": "Release to MSR - Johnson decision",
    "MSR: Judges Orders": "Release to MSR - judge's order",
    "MSR: IIP Graduate": "Release to MSR - boot camp (IIP) graduate",
    "MSR: PRB Release": "Release to MSR - Prisoner Review Board",
    "MSR: Johnson Decision Violator": "Release to MSR - Johnson decision violator",
    "MSR: Invalid Release Date": "Release to MSR - invalid release date",
    "MSR: Indeterminate": "Release to MSR - indeterminate sentence",
    "MSR: IIP MSR Violator": "Release to MSR - IIP violator",
    "MSR: New Sentence CS Violation": "Release to MSR - new sentence violation",
    "MSR: Sentence Commuted": "Release to MSR - sentence commuted",
    "MSR: 31 Day Release": "Release to MSR - 31-day release",
    "MSR: Governor Clemency": "Release to MSR - governor's clemency",
    "MSR: Governor Clemancy": "Release to MSR - governor's clemency",   # misspelt in the source
    "MSR: Court Ordered Release": "Release to MSR - court-ordered",
    "MSR: Invalid Custody Date": "Release to MSR - invalid custody date",
    "MSR: PRB Resume and Reset": "Release to MSR - PRB resume and reset",
    "Expiration of Sentence": EXPIRATION,
    "Pending Death Certificate Receipt": "Death in custody (certificate pending)",
    "Death": "Death in custody",
    "Reversal and Remand": "Conviction reversed and remanded",
    "Reversal": "Conviction reversed",
    "Court Order": "Released by court order",
    "From Illinois Custody": "Transfer from Illinois custody",
    "Board Order": "Released by board order",
    "Executive Clemency": "Executive clemency",
    "By Commutation": "Sentence commuted",
    "Pardon": "Pardon",
    "Discharge": "Discharge",
    "Received Illinois Time": "Received Illinois time",
}

_MSR_DEF = ("Released from prison to mandatory supervised release (MSR): a period of community "
            "supervision, set by law, that follows the prison part of a sentence.")

# keyed by display label
EXIT_DEF = {
    "Release to MSR - standard": _MSR_DEF + " Standard release: the person reached their "
                                 "release date after sentence credit.",
    "Release to MSR - Johnson decision": _MSR_DEF + " IDOC records this release under its "
                                         "'Johnson decision' code.",
    "Release to MSR - judge's order": _MSR_DEF + " The release was ordered by a judge.",
    "Release to MSR - boot camp (IIP) graduate": _MSR_DEF + " The person completed the Impact "
                                                 "Incarceration Program (IIP), IDOC's boot camp.",
    "Release to MSR - Prisoner Review Board": _MSR_DEF + " The release was ordered by the "
                                              "Prisoner Review Board (PRB).",
    EXPIRATION: "Released at the end of the sentence with no supervision to follow.",
    "Death in custody (certificate pending)": "Died while in IDOC custody. IDOC had not yet "
                                              "received the death certificate.",
    "Death in custody": "Died while in IDOC custody.",
    "Conviction reversed and remanded": "Released because an appeals court reversed the conviction "
                                        "and sent the case back to the trial court.",
    "Conviction reversed": "Released because an appeals court reversed the conviction.",
    "Released by court order": "Released because a court ordered it.",
    OTHER_EXIT: "All remaining exit reasons, each too small to show on its own.",
    MSR: _MSR_DEF + " Covers every way of release to MSR (standard, judge's order, Prisoner "
                    "Review Board, boot camp graduate and the rest).",
}


def exit_label(reason: str) -> str:
    if reason in EXIT_LABEL:
        return EXIT_LABEL[reason]
    if reason.startswith("MSR: "):
        return f"Release to MSR - {reason[5:].lower()}"
    return reason


def exit_def(label: str) -> str:
    if label in EXIT_DEF:
        return EXIT_DEF[label]
    if label.startswith("Release to MSR"):
        return _MSR_DEF
    return "An exit reason as IDOC records it."


# ---------------------------------------------------------------- glossary
# (section, [(term, definition)]) for the Definitions page
GLOSSARY = [
    ("Admissions", [
        ("Admission", "A person entering IDOC prison custody, counted once per person per day. "
                      "The IDOC admission data sets begin in 2018."),
        *[(ADMTYP_LABEL[k], ADMTYP_DEF[k]) for k in ADMTYP_LABEL],
    ]),
    ("Exits", [
        ("Exit", "A person leaving IDOC prison custody by release, discharge or death, counted "
                 "once per person per day. Exits are shown from 2018, when the admission data begin."),
        ("Mandatory supervised release (MSR)",
         "Community supervision that follows the prison part of a sentence, required by Illinois "
         "law. It replaced discretionary parole in 1978. A person on MSR who breaks a condition or "
         "is convicted of a new crime can be returned to prison (a technical violation or new "
         "sentence admission)."),
        (MSR, EXIT_DEF[MSR]),
        # the MSR sub-reasons, without repeating the MSR definition each time
        *[(k, v.removeprefix(_MSR_DEF + " ")) for k, v in EXIT_DEF.items()
          if k.startswith("Release to MSR - ")],
        *[(k, EXIT_DEF[k]) for k in (EXPIRATION, "Death in custody (certificate pending)",
                                     "Death in custody", "Conviction reversed and remanded",
                                     "Conviction reversed", "Released by court order", OTHER_EXIT)],
    ]),
    ("Measures", [
        ("Net change", "Admissions minus exits. A positive number means more people entered "
                       "prison than left, so the population grew."),
        ("COVID quarter", "April to June 2020 (Q2 2020), when admissions fell sharply and the prison "
                          "population dropped by about a quarter. The Net Change box shows how much "
                          "of the selected period's change happened in that quarter."),
        ("People in custody", "The IDOC prison population on June 30, the end of the state fiscal "
                              "year and IDOC's reporting date."),
        ("Incarceration rate", "People in custody per 100,000 residents of the same sex, race and "
                               "age group, using U.S. Census American Community Survey (ACS) "
                               "population counts."),
        ("Disparity", "The Black or Hispanic incarceration rate divided by the White rate. A "
                      "disparity of 3.0 means three times the White rate."),
    ]),
    ("Filters", [
        ("Sentencing county", "The Illinois county whose court imposed the sentence, which is not "
                              "necessarily where the person lived or is held."),
        ("Holding offense class", "The category of the offense that is keeping the person in prison: "
                                  "Person (offenses against people), Property, Drug or Public Order. "
                                  "On the Admissions & Exits dashboard, offenses IDOC did not classify "
                                  "are shown as Unknown."),
        ("Race / ethnicity", "As recorded by IDOC. In the census denominators Hispanic is an ethnicity "
                             "that overlaps the race groups, so totals across races leave it out."),
        ("Age group", "Age in ten-year groups (Under 18, 18-24, 25-34 and so on), measured when the "
                      "person's current time in IDOC custody began."),
        ("All (empty filter)", "A filter left empty includes everyone. The Reset filters button "
                               "returns every control on the page to its starting value."),
    ]),
]


def hover(text: str, width: int = 48) -> str:
    """A definition wrapped for a plotly hover label (which does not wrap on its own)."""
    return "<br>".join(textwrap.wrap(text, width))
