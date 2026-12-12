Feature: The dashboard link opens on the ticket being worked on
  When a ticket run starts, the orchestrator starts the dashboard on its own
  and prints a link such as http://127.0.0.1:7391/?task=GH-123. Following
  that link shows that ticket, not whichever task was active most recently.

  Background:
    Given the project has runs for tickets "GH-1" and "GH-2"
    And "GH-2" is the most recently active ticket

  Scenario: The link from a ticket run selects that ticket
    When I open the dashboard at "/?task=GH-1"
    Then the task picker shows "GH-1"

  Scenario: Without a ticket in the link, the newest ticket is shown
    When I open the dashboard at "/"
    Then the task picker shows "GH-2"

  Scenario: Choosing another ticket updates the link
    Given I opened the dashboard at "/?task=GH-1"
    When I choose "GH-2" in the task picker
    Then the page address ends with "?task=GH-2"
