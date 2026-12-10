Changelog
=========


1.2.1 (unreleased)
------------------

- Fix ``@feedback/<title>`` and ``@feedback-delete/<title>`` for non-content paths:
  match the title exactly, instead of every feedback whose title contains the same words
  (e.g. "Ricerca" also returned/deleted feedbacks of "Ricerca farmacie per turno").
  Note: on Python 3.10+ these calls need ``zope.index>=6.1``, older versions raise
  a ``KeyError`` when a word is in more than 10 feedbacks
  (https://github.com/zopefoundation/zope.index/pull/48).
  [cekk]


1.2.0 (2025-02-28)
------------------

- Feedback can now also be added for non-content paths. (Breaking) [eikichi18]


1.1.5 (2024-11-07)
------------------

- Feedbacks list update endpoint @@feedback-list.
  [folix-01]

1.1.4 (2024-08-21)
------------------

- Add feedback update endpoint.
  [folix-01]

- Add read field to the comment.
  [folix-01]


1.1.3 (2024-04-29)
------------------

- add a plone2volto url conversion method on feedback download
  [lucabel]


1.1.2 (2024-03-15)
------------------

- Fix typo in actions.xml permission.
  [cekk]


1.1.1 (2024-03-13)
------------------

- re-add actions.xml file to have a user-action needed on Volto.
  [cekk]


1.1.0 (2024-03-12)
------------------

- Only managers can access deleted feedbacks.
  [cekk]
- Allow all authenticated users to access @feedback endpoint.
  The endpoint will return only feedbacks on objects that they can edit.
  [cekk]
- Improve tests.
  [cekk]
- Install souper.plone to have its control-panel in backend.
  [cekk]
- Remove unused user action.
  [cekk]
- Add `actions` infos in @feedback endpoint, to let the frontend know what the user can do.
  [cekk]

1.0.0 (2023-02-16)
------------------

- Initial release.
  [eikichi18]
