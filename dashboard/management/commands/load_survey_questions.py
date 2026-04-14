from django.core.management.base import BaseCommand
from dashboard.models import SurveyQuestion

class Command(BaseCommand):
    help = 'Load pre-install survey questions'

    def handle(self, *args, **kwargs):
        SurveyQuestion.objects.all().delete()

        questions = [
            # General
            ('general', 'Did you take photos?', 'yes_no', 1),
            ('general', 'Distance to job from base (km and time)', 'text', 2),
            ('general', 'Cleanliness of house', 'text', 3),
            ('general', 'General appearance of house (e.g. tidy, messy)', 'text', 4),
            ('general', 'Boiler inside or outside?', 'text', 5),

            # House Info
            ('house_info', 'House Type (Apartment / Mid Terraced / Semi D / Detached)', 'text', 1),
            ('house_info', 'House Style (Bungalow / Dormer / Two Storey / Other)', 'text', 2),
            ('house_info', 'Year built', 'text', 3),
            ('house_info', 'Is space around the house good?', 'yes_no', 4),
            ('house_info', 'Type of roof (Flat / Hip / A / Other)', 'text', 5),
            ('house_info', 'Soffit colour (Black / Brown / White)', 'text', 6),
            ('house_info', 'Type of windows and doors. Are they getting new ones?', 'text', 7),
            ('house_info', 'Roof type (Natural Slate / Synthetic Slate / Flat concrete tile / Contoured Concrete Tile)', 'text', 8),
            ('house_info', 'Is hose within range of where cores are going?', 'yes_no', 9),
            ('house_info', 'Type of finish on the wall (Nap Plaster / Painted / Stone / Brick / Dash / Timber / Render)', 'text', 10),
            ('house_info', 'Is there an outside water tap?', 'yes_no', 11),
            ('house_info', 'Is there enough electricity plug in points?', 'yes_no', 12),
            ('house_info', 'Do we need to bring a generator?', 'yes_no', 13),

            # Access
            ('access', 'Good access for Van?', 'yes_no', 1),
            ('access', 'Good access for Lorry?', 'yes_no', 2),
            ('access', 'Can the CWI hose reach back of house?', 'yes_no', 3),
            ('access', 'Can the Cellulose hose reach all the attic?', 'yes_no', 4),
            ('access', 'Has the attic a stira or trapdoor?', 'text', 5),
            ('access', 'Can all attics / crawlspaces be accessed easily?', 'yes_no', 6),
            ('access', 'Is access to and around water tanks good?', 'yes_no', 7),
            ('access', 'Are all footpaths clear of obstruction?', 'yes_no', 8),
            ('access', 'Is there any walls touching or within 150mm of the house? (Detached only)', 'yes_no', 9),
            ('access', 'Are all walkways in the house clear to the attic?', 'yes_no', 10),
            ('access', 'Is accessibility to all walls good?', 'yes_no', 11),
            ('access', 'Is a MEWP required?', 'yes_no', 12),
            ('access', 'Are there any additional potential issues in this section?', 'yes_no', 13),

            # Health and Safety
            ('health_safety', 'Is a Working at Heights ticket required? (Work above 2m)', 'yes_no', 1),
            ('health_safety', 'Is lifting heavy loads required?', 'yes_no', 2),
            ('health_safety', 'Any exposed electrical wires?', 'yes_no', 3),
            ('health_safety', 'Working in confined spaces?', 'yes_no', 4),
            ('health_safety', 'Is cutting needed? (Abrasive wheels ticket needed if so)', 'yes_no', 5),
            ('health_safety', 'Is dust mitigation required?', 'yes_no', 6),
            ('health_safety', 'Is there adequate lighting in the attic?', 'yes_no', 7),
            ('health_safety', 'Are there any additional potential issues in this section?', 'yes_no', 8),

            # Electricity
            ('electricity', 'Are mains wires a problem in the attic? Can they be tied up out of the way?', 'yes_no', 1),
            ('electricity', 'ESB cable connected to the house?', 'yes_no', 2),
            ('electricity', 'Does the ESB box need extending?', 'yes_no', 3),
            ('electricity', 'Does the Satellite need extending?', 'yes_no', 4),
            ('electricity', 'Are there any additional potential issues in this section?', 'yes_no', 5),

            # Ventilation
            ('ventilation', 'Confirm how many Wall Vents', 'number', 1),
            ('ventilation', 'How many Wall Vents are needed on the Second Floor?', 'number', 2),
            ('ventilation', 'Is a Scaffold needed for Second Floor Wall Vents?', 'yes_no', 3),
            ('ventilation', 'Confirm how many Window Vents are needed?', 'number', 4),
            ('ventilation', 'What colour are the Window Vents? (White / Black / Brown)', 'text', 5),
            ('ventilation', 'Is the Soffit Aluminium or PVC?', 'text', 6),
            ('ventilation', 'How many Soffit Vents are needed?', 'number', 7),
            ('ventilation', 'Is an Angle Drill needed?', 'yes_no', 8),
            ('ventilation', 'How many Roof Vents are needed?', 'number', 9),
            ('ventilation', 'What type of Roof Vents are needed? (Slate / Tile)', 'text', 10),
            ('ventilation', 'Do we need to change any existing Vent Covers?', 'yes_no', 11),
            ('ventilation', 'Do we need to extend any Extractor Fan Pipes?', 'yes_no', 12),
            ('ventilation', 'Are there any additional potential issues in this section?', 'yes_no', 13),

            # Attic
            ('attic', 'Is there a soffit?', 'yes_no', 1),
            ('attic', 'Is the soffit being obstructed? (e.g. Fibreglass)', 'yes_no', 2),
            ('attic', 'Is there an existing walkway in the attic?', 'yes_no', 3),
            ('attic', 'Can cellulose access the whole attic? If not, where are the problems?', 'yes_no', 4),
            ('attic', 'Is carpet protection needed?', 'yes_no', 5),
            ('attic', 'Is the existing insulation up to the top of the joists? What depth?', 'yes_no', 6),
            ('attic', 'Is the attic clear?', 'yes_no', 7),
            ('attic', 'Is the attic / crawl space excessively small?', 'yes_no', 8),
            ('attic', 'Any dampness or visible leaks?', 'yes_no', 9),
            ('attic', 'Are the rafters filled with fibreglass? (Warm Roof)', 'yes_no', 10),
            ('attic', 'Downlighter protectors needed? If so, how many?', 'yes_no', 11),
            ('attic', 'Are vent cards required? If so how many?', 'yes_no', 12),
            ('attic', 'Are there any additional potential issues in this section?', 'yes_no', 13),
            ('attic', 'Scrim/Mesh fabric required for Cellulose?', 'yes_no', 14),
            ('attic', 'Do we have to extend expansion pipes into water tank? How many?', 'yes_no', 15),

            # CWI
            ('cwi', 'Are all walls Cavity Walls?', 'yes_no', 1),
            ('cwi', 'Will pets be out of the way?', 'yes_no', 2),
            ('cwi', 'Make sure house is not solid wall or timber frame', 'yes_no', 3),
            ('cwi', 'Cherry picker required? (e.g. over conservatories, uneven ground, gable over 5m)', 'yes_no', 4),
            ('cwi', 'Did you drill 1 hole in each elevation?', 'yes_no', 5),
            ('cwi', 'Is the cavity empty?', 'yes_no', 6),
            ('cwi', 'Is there existing insulation in the cavity?', 'yes_no', 7),
            ('cwi', 'Did you fill out the CWI Pre Install Survey?', 'yes_no', 8),
            ('cwi', 'Are there any additional potential issues in this section?', 'yes_no', 9),

            # EWI
            ('ewi', 'Any curved or awkward walls?', 'yes_no', 1),
            ('ewi', 'Do they need new windows/doors?', 'yes_no', 2),
            ('ewi', 'Do the cills have to be done?', 'yes_no', 3),
            ('ewi', 'Does the soffit need extending?', 'yes_no', 4),
            ('ewi', 'No. and colour and types of downpipes', 'text', 5),
            ('ewi', 'Does the satellite need extending?', 'yes_no', 6),
            ('ewi', 'Does the ESB Box need extending?', 'yes_no', 7),
            ('ewi', 'Corner Stone to be done?', 'yes_no', 8),
            ('ewi', 'What type of Reveals? (Square Corner / Patten / Band)', 'text', 9),
            ('ewi', 'Corners: Coinstones or Normal Corner?', 'text', 10),
            ('ewi', 'Any other specific details required?', 'yes_no', 11),
            ('ewi', 'Are there any additional potential issues in this section?', 'yes_no', 12),
        ]

        for section, question, answer_type, order in questions:
            SurveyQuestion.objects.create(
                section=section,
                question=question,
                answer_type=answer_type,
                order=order
            )

        self.stdout.write(self.style.SUCCESS(f'Loaded {len(questions)} survey questions'))