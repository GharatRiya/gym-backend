from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from faker import Faker
from apps.leads.models import Lead
from apps.users.models import User

fake = Faker()


class Command(BaseCommand):
    help = "Seed leads with sample data"

    def add_arguments(self, parser):
        parser.add_argument(
            '--count',
            type=int,
            default=50,
            help='Number of leads to create (default: 50)'
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing leads before seeding'
        )

    def handle(self, *args, **options):
        count = options['count']
        clear = options['clear']

        if clear:
            Lead.objects.all().delete()
            self.stdout.write(self.style.WARNING('Cleared all existing leads'))

        # Get staff users for assignment (admins and staff)
        staff_users = list(User.objects.filter(user_type__in=['admin', 'staff']))
        
        if not staff_users:
            self.stdout.write(self.style.WARNING('No staff users found. Leads will not be assigned.'))

        self.stdout.write(self.style.SUCCESS(f'Creating {count} leads...'))

        leads_created = 0
        for i in range(count):
            # Generate lead data
            gender = fake.random_element(elements=('male', 'female', 'other'))
            status = fake.random_element(elements=(
                'new', 'contacted', 'qualified', 'converted', 'lost'
            ))
            lead_source = fake.random_element(elements=(
                'website', 'walk_in', 'referral', 'social_media', 'phone', 'email', 'other'
            ))
            
            # Create lead
            lead = Lead.objects.create(
                name=fake.name(),
                phone=fake.phone_number()[:20],
                email=fake.email() if fake.boolean(chance_of_getting_true=80) else None,
                gender=gender,
                age=fake.random_int(min=18, max=65),
                goal=fake.random_element(elements=(
                    'Weight loss',
                    'Muscle building',
                    'General fitness',
                    'Sports training',
                    'Strength training',
                    'Cardio improvement',
                    'Flexibility and mobility',
                    'Body toning',
                )),
                preferred_time=fake.random_element(elements=(
                    'morning', 'afternoon', 'evening'
                )),
                plan_interested=fake.random_element(elements=(
                    'Basic Monthly',
                    'Premium Monthly',
                    'Annual Membership',
                    'Personal Training Package',
                    'Group Classes',
                )),
                lead_source=lead_source,
                status=status,
                notes=fake.text(max_nb_chars=200) if fake.boolean(chance_of_getting_true=60) else '',
                assigned_to=fake.random_element(elements=staff_users) if staff_users and fake.boolean(chance_of_getting_true=70) else None,
                follow_up_date=timezone.now().date() + timedelta(days=fake.random_int(min=1, max=14)) if status in ['new', 'contacted', 'qualified'] else None,
                last_contacted_at=timezone.now() - timedelta(days=fake.random_int(min=0, max=7)) if status in ['contacted', 'qualified', 'lost'] else None,
            )
            
            leads_created += 1
            
            # Progress indicator
            if (i + 1) % 10 == 0:
                self.stdout.write(f'Created {i + 1}/{count} leads...')

        self.stdout.write(self.style.SUCCESS(f'Successfully created {leads_created} leads'))
        
        # Show statistics
        self.stdout.write('\n' + '='*50)
        self.stdout.write(self.style.SUCCESS('Lead Statistics:'))
        self.stdout.write(f"Total Leads: {Lead.objects.count()}")
        self.stdout.write(f"New: {Lead.objects.filter(status='new').count()}")
        self.stdout.write(f"Contacted: {Lead.objects.filter(status='contacted').count()}")
        self.stdout.write(f"Qualified: {Lead.objects.filter(status='qualified').count()}")
        self.stdout.write(f"Converted: {Lead.objects.filter(status='converted').count()}")
        self.stdout.write(f"Lost: {Lead.objects.filter(status='lost').count()}")
        self.stdout.write('='*50)
