from unittest.mock import patch

from django.db import IntegrityError
from django.urls import reverse
from drf_spectacular.generators import SchemaGenerator
from rest_framework import status
from rest_framework.test import APITestCase

from apps.adres.models import Address
from apps.project.models import (
    Aannemer,
    ContactPersoon,
    SaneringsAdres,
    SaneringsProject,
    UitvoeringsAdres,
    UitvoeringsProject,
)


class ProjectAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.contact_data = {
            "email": "contact@example.com",
            "telefoon": "0201234567",
            "voornaam": "Jan",
            "achternaam": "de Vries",
            "rol": "Projectleider",
        }
        cls.contact = ContactPersoon.objects.create(**cls.contact_data)
        cls.aannemer = Aannemer.objects.create(**cls.contact_data)
        cls.project = SaneringsProject.objects.create(
            naam="Project A", contactpersoon=cls.contact
        )
        cls.other_project = SaneringsProject.objects.create(
            naam="Project B", contactpersoon=cls.contact
        )
        cls.execution = UitvoeringsProject.objects.create(
            naam="Execution A",
            saneringsproject=cls.project,
            contactpersoon=cls.contact,
            aannemer=cls.aannemer,
        )
        cls.other_execution = UitvoeringsProject.objects.create(
            naam="Execution B",
            saneringsproject=cls.other_project,
            contactpersoon=cls.contact,
            aannemer=cls.aannemer,
        )
        cls.address = Address.objects.create(
            bag_id="0000000000000001",
            nummeraanduiding_id="0000000000000002",
            street_name="Teststraat",
            number=1,
            postal_code="1000AA",
            city="Amsterdam",
        )
        cls.project_address = SaneringsAdres.objects.create(
            sanerings_project=cls.project, adres=cls.address, status="Nieuw"
        )
        SaneringsAdres.objects.create(
            # Normaalgesproken komt een adres maar in 1 saneringsproject, maar dit is niet op DB nivo uitgesloten
            sanerings_project=cls.other_project, adres=cls.address, status="Nieuw"
        )
        cls.execution_address = UitvoeringsAdres.objects.create(
            uitvoerings_project=cls.execution,
            sanerings_adres=cls.project_address,
            status="In uitvoering",
        )
        UitvoeringsAdres.objects.create(
            uitvoerings_project=cls.other_execution,
            sanerings_adres=cls.project_address,
            status="Afgerond",
        )

    def test_list_and_retrieve_projects(self):
        for basename, project in (
            ("saneringsproject", self.project),
            ("uitvoeringsproject", self.execution),
        ):
            with self.subTest(basename=basename):
                response = self.client.get(reverse(f"{basename}-list"), {"limit": 1})
                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(response.data["count"], 2)
                self.assertIsNotNone(response.data["next"])
                self.assertEqual(response.data["results"][0]["id"], project.pk)
                self.assertEqual(
                    response.data["results"][0]["contactpersoon"]["email"],
                    self.contact.email,
                )
                for field in ("voornaam", "achternaam"):
                    self.assertEqual(
                        response.data["results"][0]["contactpersoon"][field],
                        self.contact_data[field],
                    )
                self.assertEqual(response.data["results"][0]["num_adressen"], 1)
                if basename == "uitvoeringsproject":
                    self.assertEqual(response.data["results"][0]["naam"], project.naam)
                response = self.client.get(
                    reverse(f"{basename}-detail", args=[project.pk])
                )
                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(response.data["id"], project.pk)
                self.assertEqual(response.data["num_adressen"], 1)
                if basename == "uitvoeringsproject":
                    self.assertEqual(response.data["naam"], project.naam)

    def test_saneringsproject_list_can_filter_by_partial_name(self):
        response = self.client.get(
            reverse("saneringsproject-list"), {"naam": "project a"}
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.project.pk)

    def test_saneringsproject_counts_do_not_multiply_related_rows(self):
        for naam in ("Execution C", "Execution D"):
            UitvoeringsProject.objects.create(
                naam=naam,
                saneringsproject=self.project,
                contactpersoon=self.contact,
            )
        SaneringsAdres.objects.create(
            sanerings_project=self.project, adres=self.address, status="Nieuw"
        )
        empty_project = SaneringsProject.objects.create(
            naam="Empty project", contactpersoon=self.contact
        )

        response = self.client.get(reverse("saneringsproject-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = {project["id"]: project for project in response.data["results"]}
        for project, num_adressen, num_uitvoeringsprojecten in (
            (self.project, 2, 3),
            (self.other_project, 1, 1),
            (empty_project, 0, 0),
        ):
            with self.subTest(project=project.pk):
                self.assertEqual(results[project.pk]["num_adressen"], num_adressen)
                self.assertEqual(
                    results[project.pk]["num_uitvoeringsprojecten"],
                    num_uitvoeringsprojecten,
                )
                detail = self.client.get(
                    reverse("saneringsproject-detail", args=[project.pk])
                )
                self.assertEqual(detail.status_code, status.HTTP_200_OK)
                self.assertEqual(
                    detail.data["num_uitvoeringsprojecten"], num_uitvoeringsprojecten
                )

    def test_create_saneringsproject_with_new_contact(self):
        response = self.client.post(
            reverse("saneringsproject-list"),
            {"naam": "Nieuw project", "contactpersoon": self.contact_data},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        project = SaneringsProject.objects.get(pk=response.data["id"])
        self.assertEqual(project.naam, "Nieuw project")
        self.assertNotEqual(project.contactpersoon_id, self.contact.pk)
        self.assertEqual(project.contactpersoon.email, self.contact_data["email"])
        for field in ("voornaam", "achternaam"):
            self.assertEqual(
                getattr(project.contactpersoon, field), self.contact_data[field]
            )
            self.assertEqual(
                response.data["contactpersoon"][field], self.contact_data[field]
            )
        self.assertFalse(project.saneringsadres_set.exists())
        self.assertEqual(response.data["num_uitvoeringsprojecten"], 0)

    def test_create_execution_under_parent_from_url(self):
        response = self.client.post(
            reverse("saneringsproject-uitvoeringsprojecten", args=[self.project.pk]),
            {
                "naam": "Execution from API",
                "contactpersoon": self.contact_data,
                "saneringsproject": self.other_project.pk,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        execution = UitvoeringsProject.objects.get(pk=response.data["id"])
        self.assertEqual(execution.naam, "Execution from API")
        self.assertEqual(response.data["naam"], "Execution from API")
        self.assertEqual(response.data["num_adressen"], 0)
        self.assertEqual(execution.saneringsproject_id, self.project.pk)
        self.assertNotEqual(execution.contactpersoon_id, self.contact.pk)
        self.assertFalse(execution.uitvoeringsadres_set.exists())

    def test_create_execution_with_only_name_and_addresses(self):
        second_address = SaneringsAdres.objects.create(
            sanerings_project=self.project, adres=self.address, status="Nieuw"
        )
        ids = [self.project_address.pk, second_address.pk]
        response = self.client.post(
            reverse("saneringsproject-uitvoeringsprojecten", args=[self.project.pk]),
            {"naam": "Execution", "sanerings_adres_ids": [*ids, ids[0]]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["num_adressen"], 2)
        self.assertIsNone(response.data["contactpersoon"])
        self.assertEqual(response.data["sanerings_adres_ids"], ids)
        execution = UitvoeringsProject.objects.get(pk=response.data["id"])
        self.assertIsNone(execution.aannemer)
        self.assertEqual(
            list(
                execution.uitvoeringsadres_set.order_by("sanerings_adres_id").values_list(
                    "sanerings_adres_id", "status"
                )
            ),
            [(pk, "Nieuw") for pk in ids],
        )

    def test_create_execution_rejects_addresses_of_another_project(self):
        other_address = self.other_project.saneringsadres_set.get()
        for ids in ([self.project_address.pk, other_address.pk], [0], ["invalid"]):
            with self.subTest(ids=ids):
                response = self.client.post(
                    reverse(
                        "saneringsproject-uitvoeringsprojecten", args=[self.project.pk]
                    ),
                    {"naam": "Execution", "sanerings_adres_ids": ids},
                    format="json",
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("sanerings_adres_ids", response.data)
                self.assertEqual(UitvoeringsProject.objects.count(), 2)

    def test_update_execution_name_keeps_the_rest(self):
        url = reverse("uitvoeringsproject-detail", args=[self.execution.pk])
        response = self.client.patch(
            url,
            {"naam": "New name", "saneringsproject": self.other_project.pk},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["naam"], "New name")
        self.assertEqual(response.data["num_adressen"], 1)
        self.execution.refresh_from_db()
        self.assertEqual(self.execution.naam, "New name")
        self.assertEqual(self.execution.saneringsproject_id, self.project.pk)

        for naam in ("", " ", None, "a" * 256):
            with self.subTest(naam=naam):
                response = self.client.patch(url, {"naam": naam}, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("naam", response.data)
        self.execution.refresh_from_db()
        self.assertEqual(self.execution.naam, "New name")

    def test_update_execution_addresses(self):
        url = reverse("uitvoeringsproject-detail", args=[self.execution.pk])
        kept = self.project_address.pk
        added, removed = (
            SaneringsAdres.objects.create(
                sanerings_project=self.project, adres=self.address, status="Nieuw"
            ).pk
            for _ in range(2)
        )
        UitvoeringsAdres.objects.create(
            uitvoerings_project=self.execution,
            sanerings_adres_id=removed,
            status="Nieuw",
        )
        self.assertEqual(
            self.client.get(url).data["sanerings_adres_ids"], [kept, removed]
        )

        response = self.client.patch(
            url, {"sanerings_adres_ids": [added, kept, added]}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["naam"], "Execution A")
        self.assertEqual(response.data["num_adressen"], 2)
        self.assertEqual(response.data["sanerings_adres_ids"], [kept, added])

        def addresses():
            return set(
                self.execution.uitvoeringsadres_set.values_list(
                    "pk", "sanerings_adres_id", "status"
                )
            )

        # The address that stays is the same record, with its own status.
        expected = addresses()
        self.assertIn((self.execution_address.pk, kept, "In uitvoering"), expected)
        self.assertEqual(
            {row[1:] for row in expected},
            {(kept, "In uitvoering"), (added, "Nieuw")},
        )
        self.assertTrue(SaneringsAdres.objects.filter(pk=removed).exists())

        # Addresses of another project change nothing, also not the name.
        other = self.other_project.saneringsadres_set.get().pk
        response = self.client.patch(
            url, {"naam": "X", "sanerings_adres_ids": [other]}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("sanerings_adres_ids", response.data)
        self.assertEqual(addresses(), expected)
        self.execution.refresh_from_db()
        self.assertEqual(self.execution.naam, "Execution A")

    def test_create_projects_with_existing_contact(self):
        for model, url in (
            (SaneringsProject, reverse("saneringsproject-list")),
            (
                UitvoeringsProject,
                reverse("saneringsproject-uitvoeringsprojecten", args=[self.project.pk]),
            ),
        ):
            for nested_contact in (
                None,
                {
                    **self.contact_data,
                    "voornaam": "Ignored",
                    "achternaam": "Ignored",
                },
                {"email": "invalid"},
            ):
                with self.subTest(model=model.__name__, contact=nested_contact):
                    data = {
                        "naam": "Nieuw project",
                        "contactpersoon_id": self.contact.pk,
                    }
                    if nested_contact is not None:
                        data["contactpersoon"] = nested_contact
                    response = self.client.post(url, data, format="json")
                    self.assertEqual(response.status_code, status.HTTP_201_CREATED)
                    project = model.objects.get(pk=response.data["id"])
                    self.assertEqual(project.contactpersoon_id, self.contact.pk)
                    self.assertEqual(
                        response.data["contactpersoon"]["id"], self.contact.pk
                    )
                    self.assertNotIn("contactpersoon_id", response.data)
                    if model is UitvoeringsProject:
                        self.assertEqual(project.saneringsproject_id, self.project.pk)
                    self.assertEqual(ContactPersoon.objects.count(), 1)
                    self.contact.refresh_from_db()
                    for field in ("voornaam", "achternaam"):
                        self.assertEqual(
                            getattr(self.contact, field), self.contact_data[field]
                        )

    def test_invalid_contact_id_does_not_fall_back_to_nested_contact(self):
        for url in (
            reverse("saneringsproject-list"),
            reverse("saneringsproject-uitvoeringsprojecten", args=[self.project.pk]),
        ):
            for contact_id in (self.contact.pk + 1, None, "invalid"):
                with self.subTest(url=url, contact_id=contact_id):
                    response = self.client.post(
                        url,
                        {
                            "naam": "Nieuw project",
                            "contactpersoon_id": contact_id,
                            "contactpersoon": self.contact_data,
                        },
                        format="json",
                    )
                    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                    self.assertIn("contactpersoon_id", response.data)
                    self.assertEqual(ContactPersoon.objects.count(), 1)
                    self.assertEqual(SaneringsProject.objects.count(), 2)
                    self.assertEqual(UitvoeringsProject.objects.count(), 2)

    def test_list_executions_is_scoped_to_parent(self):
        response = self.client.get(
            reverse("saneringsproject-uitvoeringsprojecten", args=[self.project.pk])
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.execution.pk)
        self.assertEqual(response.data["results"][0]["num_adressen"], 1)

    def test_address_lists_are_scoped_and_include_address_and_status(self):
        for basename, project, link in (
            ("saneringsproject", self.project, self.project_address),
            ("uitvoeringsproject", self.execution, self.execution_address),
        ):
            with self.subTest(basename=basename):
                response = self.client.get(
                    reverse(f"{basename}-adressen", args=[project.pk])
                )
                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(response.data["count"], 1)
                result = response.data["results"][0]
                self.assertEqual(result["id"], link.pk)
                self.assertEqual(result["status"], link.status)
                if basename == "uitvoeringsproject":
                    result = result["sanerings_adres"]
                    self.assertEqual(result["id"], self.project_address.pk)
                    self.assertEqual(result["status"], self.project_address.status)
                self.assertEqual(result["adres"]["id"], self.address.pk)
                self.assertEqual(
                    result["adres"]["full_address"], self.address.full_address
                )
                self.assertEqual(result["adres"]["bag_id"], self.address.bag_id)

    def test_add_existing_address_to_each_project_type(self):
        project = SaneringsProject.objects.create(
            naam="New project", contactpersoon=self.contact
        )
        execution = UitvoeringsProject.objects.create(
            naam="New execution",
            saneringsproject=self.project,
            contactpersoon=self.contact,
        )
        for basename, parent, model, field, related, parent_field in (
            (
                "saneringsproject",
                project,
                SaneringsAdres,
                "adres_id",
                self.address,
                "sanerings_project",
            ),
            (
                "uitvoeringsproject",
                execution,
                UitvoeringsAdres,
                "sanerings_adres_id",
                self.project_address,
                "uitvoerings_project",
            ),
        ):
            with self.subTest(basename=basename):
                url = reverse(f"{basename}-adressen", args=[parent.pk])
                response = self.client.post(
                    url,
                    {
                        field: related.pk,
                        "status": "Nieuw",
                        parent_field: self.other_project.pk,
                    },
                    format="json",
                )
                self.assertEqual(response.status_code, status.HTTP_201_CREATED)
                link = model.objects.get(pk=response.data["id"])
                self.assertEqual(getattr(link, f"{parent_field}_id"), parent.pk)
                self.assertEqual(getattr(link, field), related.pk)
                self.assertEqual(link.status, "Nieuw")
                self.assertEqual(response.data["status"], "Nieuw")
                self.assertNotIn(field, response.data)
                address = response.data
                if basename == "uitvoeringsproject":
                    address = address["sanerings_adres"]
                self.assertEqual(address["adres"]["id"], self.address.pk)
                listed = self.client.get(url)
                self.assertEqual(listed.data["results"], [response.data])
                detail = self.client.get(
                    reverse(f"{basename}-detail", args=[parent.pk])
                )
                self.assertEqual(detail.data["num_adressen"], 1)

    def test_add_address_rejects_invalid_input_without_creating_links(self):
        for basename, parent, model, field, related in (
            (
                "saneringsproject",
                self.project,
                SaneringsAdres,
                "adres_id",
                self.address,
            ),
            (
                "uitvoeringsproject",
                self.execution,
                UitvoeringsAdres,
                "sanerings_adres_id",
                self.project_address,
            ),
        ):
            count = model.objects.count()
            for data, error_field in (
                ({"status": "Nieuw"}, field),
                ({field: None, "status": "Nieuw"}, field),
                ({field: "invalid", "status": "Nieuw"}, field),
                ({field: 999999, "status": "Nieuw"}, field),
                ({field: related.pk}, "status"),
                ({field: related.pk, "status": ""}, "status"),
            ):
                with self.subTest(basename=basename, data=data):
                    response = self.client.post(
                        reverse(f"{basename}-adressen", args=[parent.pk]),
                        data,
                        format="json",
                    )
                    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                    self.assertIn(error_field, response.data)
                    self.assertEqual(model.objects.count(), count)
            response = self.client.post(
                reverse(f"{basename}-adressen", args=[999999]),
                {field: related.pk, "status": "Nieuw"},
                format="json",
            )
            self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
            self.assertEqual(model.objects.count(), count)

    def test_execution_address_must_belong_to_parent_saneringsproject(self):
        other_address = self.other_project.saneringsadres_set.get()
        count = UitvoeringsAdres.objects.count()
        response = self.client.post(
            reverse("uitvoeringsproject-adressen", args=[self.execution.pk]),
            {"sanerings_adres_id": other_address.pk, "status": "Nieuw"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("sanerings_adres_id", response.data)
        self.assertEqual(UitvoeringsAdres.objects.count(), count)

    def test_remove_execution_address_keeps_parent_address_and_other_links(self):
        url = reverse(
            "uitvoeringsproject-adres-detail",
            args=[self.execution.pk, self.execution_address.pk],
        )
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(response.content, b"")
        self.assertFalse(
            UitvoeringsAdres.objects.filter(pk=self.execution_address.pk).exists()
        )
        self.assertTrue(
            UitvoeringsAdres.objects.filter(
                uitvoerings_project=self.other_execution
            ).exists()
        )
        self.assertTrue(
            SaneringsAdres.objects.filter(pk=self.project_address.pk).exists()
        )
        self.assertTrue(Address.objects.filter(pk=self.address.pk).exists())
        detail = self.client.get(
            reverse("uitvoeringsproject-detail", args=[self.execution.pk])
        )
        self.assertEqual(detail.data["num_adressen"], 0)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_404_NOT_FOUND)

    def test_remove_unlinked_sanerings_address_keeps_address_and_other_projects(self):
        self.project_address.uitvoeringsadres_set.all().delete()
        url = reverse(
            "saneringsproject-adres-detail",
            args=[self.project.pk, self.project_address.pk],
        )
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(response.content, b"")
        self.assertFalse(
            SaneringsAdres.objects.filter(pk=self.project_address.pk).exists()
        )
        self.assertTrue(
            SaneringsAdres.objects.filter(sanerings_project=self.other_project).exists()
        )
        self.assertTrue(Address.objects.filter(pk=self.address.pk).exists())
        detail = self.client.get(
            reverse("saneringsproject-detail", args=[self.project.pk])
        )
        self.assertEqual(detail.data["num_adressen"], 0)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_404_NOT_FOUND)

    def test_remove_sanerings_address_with_execution_links_returns_conflict(self):
        response = self.client.delete(
            reverse(
                "saneringsproject-adres-detail",
                args=[self.project.pk, self.project_address.pk],
            )
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("detail", response.data)
        self.assertTrue(
            SaneringsAdres.objects.filter(pk=self.project_address.pk).exists()
        )
        self.assertEqual(self.project_address.uitvoeringsadres_set.count(), 2)
        self.assertTrue(Address.objects.filter(pk=self.address.pk).exists())

    def test_remove_address_is_scoped_to_project_and_returns_404_for_missing_records(self):
        for basename, parent, other_parent, link, model in (
            (
                "saneringsproject",
                self.project,
                self.other_project,
                self.project_address,
                SaneringsAdres,
            ),
            (
                "uitvoeringsproject",
                self.execution,
                self.other_execution,
                self.execution_address,
                UitvoeringsAdres,
            ),
        ):
            original_count = model.objects.count()
            for project_id, link_id in (
                (other_parent.pk, link.pk),
                (parent.pk, 999999),
                (999999, link.pk),
            ):
                with self.subTest(
                    basename=basename, project_id=project_id, link_id=link_id
                ):
                    response = self.client.delete(
                        reverse(f"{basename}-adres-detail", args=[project_id, link_id])
                    )
                    self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
                    self.assertEqual(model.objects.count(), original_count)
                    self.assertTrue(model.objects.filter(pk=link.pk).exists())

    def test_sanerings_address_list_searches_street_or_postal_code_and_filters_status(
        self,
    ):
        other_address = Address.objects.create(
            bag_id="0000000000000003",
            nummeraanduiding_id="0000000000000004",
            street_name="Andere straat",
            number=2,
            postal_code="2000BB",
            city="Amsterdam",
        )
        SaneringsAdres.objects.create(
            sanerings_project=self.project, adres=other_address, status="Afgerond"
        )
        url = reverse("saneringsproject-adressen", args=[self.project.pk])

        for filters in (
            {"zoek": "test"},
            {"zoek": "1000"},
            {"status": "Nieuw"},
            {"zoek": "1000", "status": "Nieuw"},
        ):
            with self.subTest(filters=filters):
                response = self.client.get(url, filters)
                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(response.data["count"], 1)
                self.assertEqual(
                    response.data["results"][0]["id"], self.project_address.pk
                )

    def test_empty_address_list(self):
        self.execution.uitvoeringsadres_set.all().delete()
        response = self.client.get(
            reverse("uitvoeringsproject-adressen", args=[self.execution.pk])
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 0)
        self.assertEqual(response.data["results"], [])

    def test_invalid_contact_does_not_create_project_or_contact(self):
        for url in (
            reverse("saneringsproject-list"),
            reverse("saneringsproject-uitvoeringsprojecten", args=[self.project.pk]),
        ):
            for contact in (None, {}, {**self.contact_data, "email": "invalid"}):
                if contact is None and "uitvoeringsprojecten" in url:
                    continue  # An uitvoeringsproject does not need a contact.
                with self.subTest(url=url, contact=contact):
                    data = {"naam": "Invalid"}
                    if contact is not None:
                        data["contactpersoon"] = contact
                    response = self.client.post(url, data, format="json")
                    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                    self.assertIn("contactpersoon", response.data)
                    self.assertEqual(ContactPersoon.objects.count(), 1)
                    self.assertEqual(SaneringsProject.objects.count(), 2)
                    self.assertEqual(UitvoeringsProject.objects.count(), 2)

    def test_missing_name_does_not_create_contact(self):
        response = self.client.post(
            reverse("saneringsproject-list"),
            {"contactpersoon": self.contact_data},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("naam", response.data)
        self.assertEqual(ContactPersoon.objects.count(), 1)

    def test_missing_parent_returns_404_without_creating_contact(self):
        missing_pk = max(self.project.pk, self.other_project.pk) + 1
        url = reverse("saneringsproject-uitvoeringsprojecten", args=[missing_pk])
        response = self.client.post(
            url, {"contactpersoon": self.contact_data}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(ContactPersoon.objects.count(), 1)
        for basename in ("saneringsproject", "uitvoeringsproject"):
            response = self.client.get(
                reverse(f"{basename}-adressen", args=[missing_pk])
            )
            self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_project_creation_rolls_back_contact_on_failure(self):
        for model, url in (
            (SaneringsProject, reverse("saneringsproject-list")),
            (
                UitvoeringsProject,
                reverse(
                    "saneringsproject-uitvoeringsprojecten", args=[self.project.pk]
                ),
            ),
        ):
            with self.subTest(model=model.__name__):
                with patch.object(
                    model.objects, "create", side_effect=IntegrityError("Failed")
                ):
                    with self.assertRaises(IntegrityError):
                        self.client.post(
                            url,
                            {"naam": "New", "contactpersoon": self.contact_data},
                            format="json",
                        )
                self.assertEqual(ContactPersoon.objects.count(), 1)

    def test_schema_describes_paginated_nested_lists_and_creation(self):
        schema = SchemaGenerator().get_schema(request=None, public=True)
        paths = schema["paths"]
        for basename in ("saneringsprojecten", "uitvoeringsprojecten"):
            operation = paths[f"/api/v1/{basename}/{{id}}/adressen/{{adres_id}}/"][
                "delete"
            ]
            self.assertIn("204", operation["responses"])
            self.assertNotIn("content", operation["responses"]["204"])
            self.assertNotIn("requestBody", operation)
        self.assertIn(
            "409",
            paths["/api/v1/saneringsprojecten/{id}/adressen/{adres_id}/"]["delete"][
                "responses"
            ],
        )
        for path, component in (
            (
                "/api/v1/saneringsprojecten/{id}/adressen/",
                "PaginatedSaneringsAdresList",
            ),
            (
                "/api/v1/uitvoeringsprojecten/{id}/adressen/",
                "PaginatedUitvoeringsAdresList",
            ),
            (
                "/api/v1/saneringsprojecten/{id}/uitvoeringsprojecten/",
                "PaginatedUitvoeringsProjectList",
            ),
        ):
            with self.subTest(path=path):
                response_schema = paths[path]["get"]["responses"]["200"]["content"][
                    "application/json"
                ]["schema"]
                self.assertEqual(
                    response_schema["$ref"], f"#/components/schemas/{component}"
                )
        for basename, request_component, response_component in (
            ("saneringsprojecten", "AddSaneringsAdres", "SaneringsAdres"),
            ("uitvoeringsprojecten", "AddUitvoeringsAdres", "UitvoeringsAdres"),
        ):
            operation = paths[f"/api/v1/{basename}/{{id}}/adressen/"]["post"]
            self.assertEqual(
                operation["requestBody"]["content"]["application/json"]["schema"]["$ref"],
                f"#/components/schemas/{request_component}",
            )
            self.assertEqual(
                operation["responses"]["201"]["content"]["application/json"]["schema"][
                    "$ref"
                ],
                f"#/components/schemas/{response_component}",
            )
        create_schema = paths[
            "/api/v1/saneringsprojecten/{id}/uitvoeringsprojecten/"
        ]["post"]["responses"]["201"]["content"]["application/json"]["schema"]
        self.assertEqual(
            create_schema["$ref"], "#/components/schemas/UitvoeringsProjectDetail"
        )
        self.assertIn(
            "naam",
            schema["components"]["schemas"]["UitvoeringsProject"]["properties"],
        )
        for component in ("SaneringsProject", "UitvoeringsProject"):
            with self.subTest(component=component):
                self.assertEqual(
                    schema["components"]["schemas"][component]["properties"][
                        "num_adressen"
                    ]["type"],
                    "integer",
                )
