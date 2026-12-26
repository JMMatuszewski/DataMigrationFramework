@bdd @regression @integrity @negative
Feature: Preserve the chain of ownership

  Background:
    Given two independent customer portfolios

  Scenario Outline: Protect valid parents when the <attribute> is incorrect
    Given the first <attribute> is "<value>"
    When the bank records are migrated
    Then the issues for the first portfolio are <issues>
    And the second portfolio remains complete and the first retains <survivors>

    Examples:
      | attribute            | value | issues                | survivors            |
      | customer reference   | C9    | orphan,blocked_parent | customer             |
      | account reference    | A9    | orphan                | customer and account |
      | transaction currency | USD   | currency_mismatch     | customer and account |
