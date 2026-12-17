# Intent: Discord bot for tracking game bosses

**Status:** Original intent approved by Irina on 2026-12-17. Amendment 001 (2026-12-17) authorized by the developer following additional user feedback; specification amendment is a separate, pending stage.

## 1. Why the product is needed

Players need to track the next expected appearance of game bosses so they can gather in time to defeat them. The bot should relieve group members of maintaining timers themselves and reminding each other about upcoming boss appearances.

Source code for a bot has already been prepared with ChatGPT (Chappie), but there is no working Discord bot yet. Irina is generally satisfied with the proposed functionality. The primary goal is therefore to provide her with a working, accessible product, retaining the agreed functionality, continuing to provide useful estimates when defeat confirmations are missing, and allowing timers to be recovered after a boss is missed.

## 2. Target users

Irina and other Lineage2M players who track bosses together and communicate in Discord. The initial game server is サイハ2.

The bot interface and notifications must be in Japanese. All dates and times displayed to or entered by users must use Japan Standard Time (JST).

## 3. Game mechanics

- Each boss has its own respawn interval.
- The next appearance is calculated from the time the boss was defeated, using its respawn interval.
- Some bosses have less than a 100% chance of appearing at the calculated time. Therefore, the calculated time is an estimate, not a guarantee of appearance.
- Players may miss a boss's appearance or defeat, or encounter a situation in which the boss does not appear at the calculated time. In such cases, they must be able to restore tracking manually once the necessary information becomes available.

## 4. What the bot must do

### 4.1. Manage the boss list

- Add a boss by specifying its name, respawn interval and initial estimated appearance time.
- Remove a boss from the tracked list.
- Display the tracked bosses and their estimated appearance times.

### 4.2. Track respawns

- Display the next expected boss, its estimated appearance time and the remaining time.
- Allow a player to register the defeat of a particular boss.
- After registering a defeat, calculate that boss's next appearance time and continue tracking it.
- If no defeat confirmation has been received through the bot by 30 seconds after the expected appearance time, assume a defeat at that time for scheduling purposes and calculate the next expected appearance from that assumed defeat time.
- Clearly mark the resulting appearance time as probable (unconfirmed). Continue the same provisional cycle across consecutive missed confirmations; do not silently promote a probable estimate to a confirmed one.
- A subsequently reported actual defeat time or an explicit manual correction replaces the provisional estimate and clears the uncertainty arising from the missing confirmation.
- If players explicitly report that a boss did not appear, do not assume a defeat for that occurrence; suspend automatic progression for that boss until players restore its timing. This also applies when the report arrives after a provisional cycle has been calculated.
- Allow players to select a boss from a list or find it by name, including partial name matches.

### 4.3. Notifications

- Allow a Discord channel to be designated for notifications.
- Automatically send a notification to that channel five minutes before a boss's estimated appearance.
- Include the expected boss and its appearance time in the notification.
- Clearly identify probable appearance times in notifications as well as in all timer and boss-list displays.

### 4.4. Recover a cycle after a missed boss

A player must be able to manually enter or correct the timing information for a particular boss and restart its tracking cycle if its previous appearance or defeat was missed, or if it did not appear at the calculated time.

Missing one boss must not prevent tracking other bosses or receiving their notifications.

The bot must distinguish an assumed defeat from an actual reported defeat. An assumed defeat is a scheduling hypothesis, not a confirmed event. If reliable information becomes available later, players must be able to correct the resulting estimate manually.

### 4.5. Ease of use

The bot must provide clear help for available actions. Everyday use must not require programming knowledge, hosting access or contacting the developer.

## 5. Hosting and operation

- The bot must be accessible in Discord and operate around the clock without requiring Irina to keep her computer on.
- Hosting and technical maintenance are provided on the developer's existing Hetzner infrastructure.
- The boss list, timers and settings must persist through normal bot restarts.
- The proposed organizational arrangement is for Irina to own the Discord application while the developer provides hosting and technical maintenance.

## 6. Initial version scope

The initial version addresses the needs of the current player group. Supporting multiple independent guilds or game servers is not currently a confirmed requirement.

Automatically obtaining game data and calculating numerical boss appearance probabilities are outside the agreed scope. The provisional continuation of timers described in section 4.2 is in scope; it is a simple scheduling assumption, not a statistical prediction.

The supplied source code is a functional reference, not a mandatory technical solution. The choice of architecture, technologies, specific commands, manual timer correction methods and access rules belongs to the next stage: specification.

## 7. Success criteria

The product can be considered to have achieved its initial goal when:

- Irina can add a working bot to the intended Discord server.
- Players can independently configure the boss list, view estimated appearance times and register defeats.
- The bot automatically warns players five minutes before estimated boss appearances.
- When a defeat goes unconfirmed, tracking continues automatically using the 30-second assumption; all resulting provisional times and alerts are clearly marked as probable.
- Players can manually restore tracking after a missed boss or a boss that did not appear, and can replace provisional times with better information.
- The bot operates in Japanese, uses Japanese time and does not require the developer's day-to-day participation.

## 8. Approval

This document describes the purpose of the product and its expected capabilities, not the implementation. Once approved by Irina, it serves as the basis for preparing the specification. The working product name is Noroshi (ノロシ), pending Irina's feedback.

## 9. Amendment 001 — Continue tracking without confirmation (2026-12-17)

**Reason:** Players may not report every defeat in Discord. Requiring a report to advance every timer would cause the bot to stop providing useful reminders precisely when players miss an event. A clearly labeled provisional estimate is more useful than no estimate, provided players can correct it and the bot never misrepresents an assumption as fact.

**Change:** Sections 1, 2, 4.2–4.4, 6 and 7 reflect the additional feedback and the agreed provisional-continuation behavior. The game name and working product name are also recorded. The 30-second assumption is the product-level requirement; its implementation and any optional configuration are to be addressed in the specification amendment. The existing specification remains at its pre-amendment revision until that separate stage is authorized and completed.
