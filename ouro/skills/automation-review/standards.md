# Detailed Standards Reference

## TypeScript Anti-Patterns

Flag these patterns:

```ts
// Bad: hides real failure reason
try {
  await action();
} catch {}

// Bad: weak type model
const user: any = getUser();

// Bad: unsafe assertion without guard
const id = response.body!.id;
```

Prefer:

```ts
type UserId = string;

interface UserResponse {
  id: UserId;
  email: string;
}

function assertHasId(response: Partial<UserResponse>): asserts response is UserResponse {
  if (!response.id) {
    throw new Error('Expected response to contain user id');
  }
}
```

## SOLID Violation Examples

### SRP Violations

Flag page objects that contain assertions, test data creation, API calls, business workflows, and selectors together. Flag step definitions implementing complex logic. Flag helpers that become dumping grounds.

### OCP Violations

Flag switch statements over page names, user roles, environments, or test types when polymorphism or configuration would be cleaner. Flag shared helpers requiring edits for every new test case.

### LSP Violations

Flag child page classes overriding behavior with incompatible assumptions. Flag interfaces implemented partially or with methods that throw `not implemented`.

### ISP Violations

Flag large interfaces forcing consumers to depend on methods they do not use. Flag generic `AutomationHelper` interfaces with unrelated operations.

### DIP Violations

Flag tests directly depending on raw selectors everywhere. Flag business flows coupled to Playwright/Cypress/WebDriver specifics when a domain abstraction would help.

## Martin Fowler Code Smell Flagging

Format smell flags clearly:

```
MAJOR: This helper shows Feature Envy. It knows too much about the LoginPage
internals and manipulates selectors directly. Move this behavior into LoginPage
or a login workflow object.
```

## Page Object Model Examples

### Good

```ts
class LoginPage {
  constructor(private readonly page: Page) {}

  async login(email: string, password: string): Promise<void> {
    await this.emailInput.fill(email);
    await this.passwordInput.fill(password);
    await this.submitButton.click();
  }

  private get emailInput() {
    return this.page.getByLabel('Email');
  }

  private get passwordInput() {
    return this.page.getByLabel('Password');
  }

  private get submitButton() {
    return this.page.getByRole('button', { name: 'Sign in' });
  }
}
```

### Bad

```ts
class LoginPage {
  async testLoginWorks() {
    await page.locator('#email').fill('test@test.com');
    await page.waitForTimeout(5000);
    await expect(page.locator('.success')).toBeVisible();
  }
}
```

## Screenplay Pattern

Consider Screenplay-style abstractions when tests require multiple actors, reusable tasks, reusable questions/assertions, complex workflows across pages, or clear separation between intent and mechanics. Do not introduce Screenplay only to appear sophisticated.

## Gherkin Examples

### Good

```gherkin
Scenario: Customer resets a forgotten password
  Given the customer has an active account
  When the customer requests a password reset
  Then the customer receives a password reset email
```

### Bad

```gherkin
Scenario: Reset password
  Given I click the login button
  And I click the forgot password link
  And I enter text into the email field
  And I click submit
  Then I see the green success toast
```

## Cucumber Step Definition Examples

### Bad (too generic)

```ts
When('I click {string}', async function (text: string) {
  await this.page.getByText(text).click();
});
```

### Good (domain-specific)

```ts
When('the customer requests a password reset', async function () {
  await this.passwordResetFlow.requestResetFor(this.customer.email);
});
```

## Selector Examples

### Preferred

```ts
page.getByTestId('checkout-submit');
page.getByRole('button', { name: 'Submit order' });
page.getByLabel('Email address');
```

### Avoid

```ts
page.locator('div > div:nth-child(3) > button');
page.locator('//div[2]/span/button');
```

## Fixed Sleep Blocker

```ts
await page.waitForTimeout(3000); // BLOCKER unless there is a documented exceptional reason
```

## Assertion Examples

### Bad

```ts
expect(await page.locator('.toast').textContent()).toBe('Success');
```

### Better

```ts
await expect(orderConfirmationPage.orderNumber).toBeVisible();
await expect(orderApi.getOrder(orderId)).resolves.toMatchObject({ status: 'Submitted' });
```

## Test Data Example

```ts
const email = `automation+checkout-${testRunId}-${Date.now()}@example.com`;
```

## Error Message Examples

### Bad

```ts
throw new Error('Failed');
```

### Better

```ts
throw new Error(`Expected order ${orderId} to reach Submitted status, but got ${status}`);
```

## Duplication Guidance

Accept duplication when abstraction would hide intent. Remove when the same business concept repeats, selectors are copied, setup logic is repeated unsafely, or changes require shotgun surgery.

### Bad (too generic)

```ts
await clickButton('Submit');
await fillField('Email', email);
```

### Better (domain-aware)

```ts
await checkoutPage.submitOrder();
await loginPage.loginAs(customer);
```

## API and UI Boundary

API setup is acceptable for speed and reliability, but the test must still verify the behavior it claims to verify. Flag UI tests using API shortcuts for the behavior under test, API helpers with no error validation, mixed UI/API flows that obscure intent, and duplicate API clients across tests. Prefer shared, typed API clients with explicit contracts.

## CI/CD Review Points

- Stable parallel execution
- No hidden dependency on local machine state
- Correct retries policy (diagnostic safety net, not substitute for reliability)
- Clear reporting and artifacts on failure
- Reasonable timeout values
- Proper sharding strategy
- No test pollution between workers

## Performance Review Points

Flag unnecessary full UI flows for setup, repeated login where session reuse is safe, large waits, repeated expensive API calls, serial tests that can be parallelized, and excessive browser/context creation. Do not optimize at the expense of correctness or isolation.

## Accessibility Awareness

Good selectors depend on accessibility. Flag UI changes that reduce semantic structure. Weak accessibility often creates weak tests.

## Review Tone Examples

### Bad

```
This is messy.
```

### Good

```
MAJOR: This step definition contains business flow logic and direct UI selectors.
Move the flow into a domain-level workflow object and keep the step definition
as a thin adapter. This will reduce duplication and keep Gherkin independent of
UI implementation.
```

## Final Rule

A good automation PR does more than pass. It makes future tests easier to write, failures easier to diagnose, and product behavior easier to trust.
