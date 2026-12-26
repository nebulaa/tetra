---
title: Role checks
level: beginner
needs: [access-control.object-level-checks]
summary: |
  Some actions are only for some people, such as refunding a payment or making a new administrator. When the server does
  not check the role for each action, ordinary users can call administrative functions directly, or give themselves a
  better role by sending an extra field. Good applications refuse by default, name permissions after actions, decide in
  one place on the server, and test the combinations that must be refused.
sheets: [Authorization_Cheat_Sheet.md, Access_Control_Cheat_Sheet.md, Mass_Assignment_Cheat_Sheet.md]
resources:
  - {title: "API5:2023 Broken Function Level Authorization", url: "https://owasp.org/API-Security/editions/2023/en/0xa5-broken-function-level-authorization/", type: doc, source: OWASP}
  - {title: "API3:2023 Broken Object Property Level Authorization", url: "https://owasp.org/API-Security/editions/2023/en/0xa3-broken-object-property-level-authorization/", type: doc, source: OWASP}
  - {title: "Access control vulnerabilities, with labs", url: "https://portswigger.net/web-security/access-control", type: lab, source: PortSwigger}
opener: >-
  An application shows the "Delete user" button only to administrators. A curious user without that button wants to delete
  someone anyway. What might they try?
ideas:
  - id: hidden-is-not-closed
    title: What hiding a button does
    idea: >-
      It keeps the page tidy. The address behind the button still answers anyone who sends the request, so the server has to
      check the role each time.
  - id: refuse-by-default
    title: What happens to a forgotten endpoint
    idea: >-
      If the rule is "allowed unless somebody said no", every forgotten endpoint is open. Turn it round: refused until
      somebody says who may use it. A mistake then causes a complaint and not a leak.
  - id: extra-fields
    title: Becoming an administrator with one extra word
    idea: >-
      If the application copies every field it receives into the record, someone will send "role": "admin". List the fields a
      person may change, and ignore or refuse the rest.
  - id: permission-not-role
    title: What the code should ask
    idea: >-
      Ask "may this person refund?" and not "is this person a manager?". Which role may do what then lives in one table, and
      a new role does not mean searching through the code.
  - id: role-plus-record
    title: When a role is not enough
    idea: >-
      A manager may refund, but only in their own shop, and perhaps only up to an amount. The action and the record both have
      to be checked, at the same moment.
  - id: test-the-refusals
    title: What to test
    idea: >-
      People test that the right person can. The dangerous half is that the wrong person cannot. Write down who may do what,
      and check every refusal in the table.
checks:
  - q: What is the difference between object-level and function-level authorization?
    a: Object-level asks whether this record is yours. Function-level asks whether you may perform this kind of action at all.
  - q: What is mass assignment?
    a: The application copies all fields of a request into a record, so a caller can set fields such as role or price that were never meant to be theirs.
boss:
  questions:
    - ideas: [hidden-is-not-closed, refuse-by-default]
      q: >-
        How would an ordinary user find and call administrative functions in a web application, and what design makes a forgotten
        check harmless?
      rubric:
        - They read the JavaScript, the API documentation or guess addresses, and send the request directly
        - They try other methods on known addresses, such as PUT or DELETE
        - A design that refuses by default closes every endpoint until a rule is declared for it
        - A test or a check at startup can list endpoints that have no rule
      followups:
        - Where would you keep the list of endpoints that are open on purpose?
    - ideas: [extra-fields]
      q: >-
        A profile endpoint accepts JSON and saves it to the user record. Explain how someone makes themselves an administrator,
        and give two ways to prevent it.
      rubric:
        - They add a field such as role or is_admin that the page never sends, and the server saves it
        - Accept only a list of allowed fields, for example with a separate input type for this endpoint
        - Keep sensitive fields out of general updates, and change them only through their own checked function
      followups:
        - The same mistake in the other direction shows too much. Can you give an example?
    - ideas: [permission-not-role, role-plus-record]
      q: >-
        The code contains `if user.role == "manager"` in sixty places. A new role, "deputy", may do some of what managers do. What
        do you suggest?
      rubric:
        - Name permissions after actions, such as refund:create, and ask for those in the code
        - Keep the mapping from roles to permissions in one place
        - Move the decision into one function that also gets the record, because a role alone is often not enough
        - Change over step by step, with tests that hold the present behaviour still
      followups:
        - When would you reach for a separate policy engine?
    - ideas: [test-the-refusals, refuse-by-default]
      q: >-
        You have five roles and forty actions. How do you test that access is right without writing two hundred tests by hand?
      rubric:
        - Write the table of roles and actions down as data, agreed with people who know the business
        - Generate a test for each cell, for refusals as well as permissions
        - Include someone who is not signed in, and someone from another customer
        - Fail when an endpoint exists that is not in the table
      followups:
        - Who should be asked when a cell changes?
    - move: spot
      ideas: [extra-fields, refuse-by-default, hidden-is-not-closed]
      q: >-
        Only administrators of a clinic should invite staff or change roles. Everybody may edit their own profile. Mark the lines
        that let an ordinary member gain more than that.
      exhibit:
        title: staff/routes.js
        language: javascript
        text: |
          const router = express.Router()
          router.use(requireSession)

          router.post('/staff/invite', requirePermission('staff:invite'), async (req, res) => {
            await invite(req.user.clinicId, req.body.email)
            res.sendStatus(204)
          })

          router.patch('/me', async (req, res) => {
            await db.users.update(req.user.id, req.body)
            res.sendStatus(204)
          })

          // The menu shows this only to administrators.
          router.put('/staff/:id/role', async (req, res) => {
            const role = Role.parse(req.body.role)
            await db.users.update({ id: req.params.id, clinicId: req.user.clinicId }, { role })
            res.sendStatus(204)
          })
      problems:
        - find: 'await db.users.update(req.user.id, req.body)'
          why: >-
            The whole body is saved. A member can send a role or another clinic's ID and it is written to their own record.
        - find: "router.put('/staff/:id/role', async (req, res) => {"
          why: >-
            There is no permission check, only a comment about a menu. Anyone with a session can send this request and make
            themselves administrator. The clinic check inside is right, and does not help here.
    - ideas: [role-plus-record, permission-not-role]
      q: >-
        In a clinic, doctors may read the records of patients they treat, and in an emergency those of any patient. How would you
        express that, and what do you do about the emergency rule?
      rubric:
        - The rule depends on a relationship between doctor and patient, so a role by itself is too coarse
        - The decision takes the person, the action, the record and the situation
        - The emergency path exists and works at once, asks for a reason, and is limited in time
        - Each use is recorded and looked at afterwards by somebody
      followups:
        - What goes wrong if you leave the emergency path out?
---

## May you do this at all?

The last topic asked whether a **record** is yours. This one asks whether an **action** is yours. An order may belong to your shop, and only some people in the shop may refund it.

Attackers call this moving **upwards**: an ordinary user does what only an administrator should.

## A hidden button is an open door

```js
{user.isAdmin && <DeleteButton />}
```

This decides what is on the screen. The address behind the button still answers whoever asks. People find these addresses easily: they are in the JavaScript, in the API documentation, or a short guess away (`/admin/users`).

Changing the **method** is another trick. `GET /users/7` is for everyone, and somebody forgot that `DELETE /users/7` exists too.

The page may hide things to be kind. The server has to decide.

## Refuse by default

There are two ways to build this:

- **Open unless closed.** Each handler must remember to check. Forget once, and there is a hole nobody notices.
- **Closed unless opened.** Without a declared rule, the request is refused. Forget once, and a colleague complains within the hour.

Choose the second. It also helps to check at startup or in a test that every endpoint has a rule, with a short written list of the ones that are open on purpose, such as login.

## The extra field

An endpoint for editing your profile:

```python
user.update(**request.json())
```

The page sends `name` and `phone`. The attacker sends:

```json
{ "name": "Sam", "role": "admin" }
```

The record now says `admin`. This is **mass assignment**. List what may be changed:

```python
class ProfileChange(BaseModel):
    name: str
    phone: str
```

The mirror image is showing too much. An endpoint that returns the whole user record also returns the password hash, internal notes and the flag that says "under investigation". List what goes **out** as well.

## Ask for the permission, not the role

```python
if user.role == "manager": ...              # sixty copies of this
if allowed(user, "refund:create", order):   # one decision, one place
```

Roles change. A company adds a deputy, or splits a role in two. If the code asks for roles, each change is a hunt through sixty files. If it asks for permissions, one table changes.

The function also gets the **record**. A role alone is rarely the whole truth: a manager may refund, in their own shop, up to a limit, and not their own purchase. You will meet these names:

| Style | Decides by |
|---|---|
| Role-based, RBAC | The person's role |
| Attribute-based, ABAC | Properties of the person, the record and the situation |
| Relationship-based, ReBAC | How the person is connected to the record, such as "treats this patient" |

Most applications begin with roles and add the others where they need them. When many services need the same rules, a policy engine that stands beside them can be worth it. For one application, a function is enough.

## Check at the moment it counts

A role can be taken away while someone is signed in. If the role sits in a long-lived token, the person keeps it until the token runs out. For sensitive actions, look up the present state, or keep tokens short.

## Test the refusals

Almost every test asks whether the right person can. Write the other half:

| | Member | Manager | Admin | Not signed in |
|---|---|---|---|---|
| Edit own profile | yes | yes | yes | no |
| Refund | no | yes | yes | no |
| Change roles | no | no | yes | no |

Keep the table as data and let a test go through each cell. The "no" cells are the ones that matter. The table also makes a good page to show the people who run the business. They will find mistakes in it that no engineer can.

## In a review

1. What happens to a new endpoint with no rule?
2. Which endpoints save whatever fields arrive?
3. Which answers contain fields the page does not use?
4. Can someone change their own role, by any route?
5. How long does a removed role keep working?
