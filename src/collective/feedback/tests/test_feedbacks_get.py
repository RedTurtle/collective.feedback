# -*- coding: utf-8 -*-
from collective.feedback.interfaces import ICollectiveFeedbackStore
from collective.feedback.testing import RESTAPI_TESTING
from datetime import datetime
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import SITE_OWNER_NAME
from plone.app.testing import SITE_OWNER_PASSWORD
from plone.app.testing import TEST_USER_ID
from plone.restapi.serializer.converters import json_compatible
from plone.restapi.testing import RelativeSession
from souper.soup import get_soup
from souper.soup import Record
from zope.component import getUtility

import transaction
import unittest


class TestGet(unittest.TestCase):
    layer = RESTAPI_TESTING

    def add_record(self, date=None, vote="", uid="", comment="", title="", read=False):
        if not date:
            date = datetime.now()

        soup = get_soup("feedback_soup", self.portal)

        transaction.commit()

        record = Record()
        record.attrs["vote"] = vote
        record.attrs["date"] = date

        if comment:
            record.attrs["comment"] = comment
        if uid:
            record.attrs["uid"] = uid
        if title:
            record.attrs["title"] = title
        if read:
            record.attrs["read"] = read

        soup.add(record)
        transaction.commit()

    def setUp(self):
        self.app = self.layer["app"]
        self.portal = self.layer["portal"]
        self.portal_url = self.portal.absolute_url()
        self.url = "{}/@feedback".format(self.portal_url)
        self.tool = getUtility(ICollectiveFeedbackStore)

        setRoles(self.portal, TEST_USER_ID, ["Manager"])

        api.user.create(
            email="member@example.com",
            username="member",
            password="secret!!",
        )
        api.user.create(
            email="global@example.com",
            username="global",
            password="secret!!",
        )

        api.user.create(
            email="local@example.com",
            username="local",
            password="secret!!",
        )
        # create some contents
        self.document = api.content.create(
            title="document", container=self.portal, type="Document"
        )
        api.content.transition(obj=self.document, transition="publish")

        self.restricted_document = api.content.create(
            title="restricted document", container=self.portal, type="Document"
        )

        transaction.commit()

        api.user.grant_roles(
            username="global",
            roles=["Editor"],
        )
        api.user.grant_roles(
            username="local", roles=["Editor"], obj=self.restricted_document
        )

        self.api_session = RelativeSession(self.portal_url)
        self.api_session.headers.update({"Accept": "application/json"})
        self.api_session.auth = (SITE_OWNER_NAME, SITE_OWNER_PASSWORD)

        transaction.commit()

    def tearDown(self):
        self.api_session.close()
        self.tool.clear()

    def test_anon_cant_access_endpoint(self):
        api_session = RelativeSession(self.portal_url)
        api_session.headers.update({"Accept": "application/json"})
        self.assertEqual(api_session.get(self.url).status_code, 401)

    def test_admin_can_access_endpoint(self):
        self.assertEqual(self.api_session.get(self.url).status_code, 200)

    def test_other_users_can_access_endpoint(self):
        for username in ["member", "local", "global"]:
            api_session = RelativeSession(self.portal_url)
            api_session.headers.update({"Accept": "application/json"})
            api_session.auth = (username, "secret!!")
            self.assertEqual(api_session.get(self.url).status_code, 200)

    def test_endpoint_returns_data(self):
        response = self.api_session.get(self.url)
        res = response.json()
        self.assertEqual(res["items_total"], 0)
        now = datetime.now()
        self.add_record(vote=1, comment="is ok", date=now)

        response = self.api_session.get(self.url)
        res = response.json()

        self.assertEqual(res["items_total"], 1)
        self.assertEqual(
            res["items"],
            [
                {
                    "comments": 1,
                    "has_unread": True,
                    "last_vote": json_compatible(now),
                    "title": "",
                    "uid": "",
                    "vote": 1.0,
                }
            ],
        )

    def test_basic_user_cant_see_data(self):
        now = datetime.now()
        self.add_record(
            vote=1, date=now, comment="is ok for member", uid=self.document.UID()
        )
        api_session = RelativeSession(self.portal_url)
        api_session.headers.update({"Accept": "application/json"})
        api_session.auth = ("member", "secret!!")

        response = api_session.get(self.url)
        res = response.json()

        self.assertEqual(res["items_total"], 0)

    def test_global_editor_can_see_all_data(self):
        now = datetime.now()
        self.add_record(
            vote=1, date=now, comment="is ok for global", uid=self.document.UID()
        )
        self.add_record(
            vote=1,
            date=now,
            comment="ok also for restricted",
            uid=self.restricted_document.UID(),
        )
        api_session = RelativeSession(self.portal_url)
        api_session.headers.update({"Accept": "application/json"})
        api_session.auth = ("global", "secret!!")

        response = api_session.get(self.url)
        res = response.json()

        self.assertEqual(res["items_total"], 2)

    def test_local_editor_can_see_only_data_for_his_contents(self):
        now = datetime.now()
        self.add_record(
            vote=1, date=now, comment="is ok for global", uid=self.document.UID()
        )
        self.add_record(
            vote=1,
            date=now,
            comment="ok also for restricted",
            uid=self.restricted_document.UID(),
        )
        api_session = RelativeSession(self.portal_url)
        api_session.headers.update({"Accept": "application/json"})
        api_session.auth = ("local", "secret!!")

        response = api_session.get(self.url)
        res = response.json()

        self.assertEqual(res["items_total"], 1)
        self.assertEqual(res["items"][0]["uid"], self.restricted_document.UID())

    def test_only_admins_can_see_deleted_contents(self):
        now = datetime.now()
        self.add_record(vote=1, date=now, comment="is ok", uid=self.document.UID())
        self.add_record(
            vote=1,
            date=now,
            comment="ok for deleted content",
            uid="1d94d41bc1a441f8bbb9ae547131be0d",
        )

        response = self.api_session.get(self.url)
        res = response.json()
        self.assertEqual(res["items_total"], 2)

        api_session = RelativeSession(self.portal_url)
        api_session.headers.update({"Accept": "application/json"})
        api_session.auth = ("global", "secret!!")

        response = api_session.get(self.url)
        res = response.json()

        self.assertEqual(res["items_total"], 1)

    def test_actions_list_returned(self):
        response = self.api_session.get(self.url)
        res = response.json()
        self.assertIn("actions", res)

    def test_users_with_permission_have_can_delete_feedbacks_action(self):
        response = self.api_session.get(self.url)
        res = response.json()
        self.assertIn("can_delete_feedbacks", res["actions"])
        self.assertTrue(res["actions"]["can_delete_feedbacks"])

    def test_users_without_permission_dont_have_can_delete_feedbacks_action(self):
        api_session = RelativeSession(self.portal_url)
        api_session.headers.update({"Accept": "application/json"})
        api_session.auth = ("global", "secret!!")

        response = api_session.get(self.url)
        res = response.json()

        self.assertIn("can_delete_feedbacks", res["actions"])
        self.assertFalse(res["actions"]["can_delete_feedbacks"])

    def test_has_unread_filter(self):
        response = self.api_session.get(self.url)
        res = response.json()

        self.assertEqual(res["items_total"], 0)

        now = datetime.now()

        self.add_record(vote=1, comment="is ok", date=now, read=True)

        response = self.api_session.get(self.url)

        res = response.json()

        self.assertEqual(res["items_total"], 1)

        self.assertEqual(
            res["items"],
            [
                {
                    "comments": 1,
                    "last_vote": json_compatible(now),
                    "title": "",
                    "uid": "",
                    "vote": 1.0,
                    "has_unread": False,
                }
            ],
        )

        self.add_record(vote=1, comment="is ok", date=now, read=False)

        # has_unread=true case
        response = self.api_session.get(self.url + "?has_unread=true")

        self.assertEqual(
            response.json()["items"],
            [
                {
                    "comments": 2,
                    "last_vote": json_compatible(now),
                    "title": "",
                    "uid": "",
                    "vote": 1.0,
                    "has_unread": True,
                }
            ],
        )

        self.add_record(vote=1, comment="is ok", date=now)

        # has_unread=false case
        response = self.api_session.get(self.url + "?has_unread=false")

        self.assertEqual(response.json()["items"], [])

    def test_single_page_feedbacks_match_exact_title_only(self):
        now = datetime.now()
        self.add_record(vote=4, date=now, comment="ok", title="Ricerca")
        self.add_record(vote=2, date=now, comment="ko", title="Ricerca")
        self.add_record(vote=1, date=now, title="Ricerca avanzata")
        self.add_record(
            vote=3, date=now, title="Ricerca farmacie", uid=self.document.UID()
        )

        response = self.api_session.get(self.url + "/Ricerca")
        res = response.json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(res["items_total"], 2)
        self.assertEqual(sorted(x["vote"] for x in res["items"]), [2, 4])

    def test_single_page_feedbacks_with_many_records(self):
        # zope.index < 6.1 breaks text searches on Python 3.10+ when a word
        # is in more than 10 documents (KeyError in okascore)
        now = datetime.now()
        for i in range(15):
            self.add_record(vote=i % 5 + 1, date=now, title="Ricerca")

        response = self.api_session.get(self.url + "/Ricerca")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["items_total"], 15)

    def test_delete_single_page_feedbacks_match_exact_title_only(self):
        now = datetime.now()
        self.add_record(vote=4, date=now, title="Ricerca")
        self.add_record(vote=1, date=now, title="Ricerca avanzata")
        self.add_record(
            vote=3, date=now, title="Ricerca farmacie", uid=self.document.UID()
        )

        response = self.api_session.delete(self.url + "-delete/Ricerca")
        transaction.commit()

        self.assertEqual(response.status_code, 204)
        self.assertEqual(
            sorted(x.attrs.get("title") for x in self.tool.search()),
            ["Ricerca avanzata", "Ricerca farmacie"],
        )
