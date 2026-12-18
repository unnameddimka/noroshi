# Intent: Discord bot for tracking game bosses

**Status:** Current developer-authorized product intent; Irina's feedback on the revised maintenance-reset requirements is pending.

## 1. Why the product is needed

Players need to track the next expected appearance of game bosses so they can gather in time to defeat them. Knowing the game's appearance probabilities, where established, helps players prioritize upcoming fights. The bot should relieve group members of maintaining timers themselves and reminding each other about upcoming boss appearances.

The project started from source code prepared with ChatGPT (Chappie). Irina has since reported using Noroshi on the intended Discord server and has provided initial feedback. The goal remains to provide a working, accessible product that retains the agreed functionality, continues to provide useful estimates when defeat confirmations are missing, and allows tracking to be recovered after a missed boss or game maintenance.

Players may not report every defeat in Discord. Requiring a report to advance every timer would cause the bot to stop providing useful reminders precisely when players miss an event. A clearly labeled provisional estimate is more useful than no estimate, provided players can correct it and the bot never misrepresents an assumption as fact.

## 2. Target users

Irina and other Lineage2M players who track bosses together and communicate in Discord. The initial game server is サイハ2.

The bot interface and notifications must be in Japanese. All dates and times displayed to or entered by users must use Japan Standard Time (JST).

## 3. Game mechanics

- Each boss has its own respawn interval.
- After a defeat, the next appearance is calculated from the defeat time using the boss's ordinary respawn interval.
- For bosses whose tracking cycle restarts after game maintenance, the first expected appearance is based on the actual end of maintenance and the boss's own initial post-maintenance delay. This delay is a separate timing parameter from the ordinary respawn interval and may be zero or unknown. Neither applicability to every boss nor the timing values for every boss are established.
- Some bosses have less than a 100% chance of appearing at the calculated time. Therefore, the calculated time is an estimate, not a guarantee of appearance. The game-defined appearance probability is distinct from uncertainty in the bot's estimated time. Even a known 100% probability does not prove that the previous defeat was reported, that the estimated time is reliable, or that the boss actually appeared.
- Players may miss a boss's appearance or defeat, or encounter a situation in which the boss does not appear at the calculated time. In such cases, they must be able to restore tracking manually once the necessary information becomes available.

## 4. What the bot must do

### 4.1. Manage the boss list

- Add a boss by specifying its name, ordinary respawn interval and initial estimated appearance time.
- Maintain the initial post-maintenance delay for applicable bosses, including the ability to supply missing delay information. Distinguish a known zero delay from an unknown delay.
- Remove a boss from the tracked list.
- Display the tracked bosses and their estimated appearance times.
- Maintain known game-defined appearance probabilities as optional catalog information, editable under the existing administrator role split. Allow players to see the relevant known probability alongside the estimated appearance time when planning fights. Use sourced values, including 100% only when established; omit unknown probabilities from the compact overview and never guess a value or substitute 100% for missing information. Do not assume the same probability applies to different kinds of appearance without evidence.

### 4.2. Track respawns

- Display the next expected boss, its estimated appearance time and the remaining time.
- Allow a player to register the defeat of a particular boss.
- After registering a defeat, calculate that boss's next appearance time and continue tracking it.
- If no defeat confirmation has been received through the bot by the end of the assumed-defeat delay after the expected appearance time (30 seconds by default, configurable per boss), assume a defeat at that time for scheduling purposes and calculate the next expected appearance from that assumed defeat time.
- Clearly mark the resulting appearance time as probable (unconfirmed). Continue the same provisional cycle across consecutive missed confirmations; do not silently promote a probable estimate to a confirmed one.
- A subsequently reported actual defeat time or an explicit manual correction replaces the provisional estimate and clears the uncertainty arising from the missing confirmation.
- If players explicitly report that a boss did not appear, do not assume a defeat for that occurrence; suspend automatic progression for that boss until players restore its timing. This also applies when the report arrives after a provisional cycle has been calculated.
- Allow players to select a boss from a list or find it by name, including partial name matches.

### 4.3. Notifications

- Allow a Discord channel to be designated for notifications.
- Automatically send a notification to that channel five minutes before a boss's estimated appearance.
- Include the expected boss and its appearance time in the notification.
- Clearly identify probable appearance times in notifications as well as in all timer and boss-list displays.

### 4.4. Recover or reinitialize tracking cycles

#### Recover a cycle after a missed boss

A player must be able to manually enter or correct the timing information for a particular boss and restart its tracking cycle if its previous appearance or defeat was missed, or if it did not appear at the calculated time.

Missing one boss must not prevent tracking other bosses or receiving their notifications.

The bot must distinguish an assumed defeat from an actual reported defeat. An assumed defeat is a scheduling hypothesis, not a confirmed event. If reliable information becomes available later, players must be able to correct the resulting estimate manually.

#### Reinitialize tracking after game maintenance

Game maintenance can end later than scheduled. Players need to be able to reinitialize the tracking of all applicable bosses together, using the actual maintenance-end date and time (JST), without correcting each boss individually.

For each applicable boss with a known initial post-maintenance delay, calculate its first expected appearance from that actual end time and its own delay. After a reported defeat, continue with the ordinary respawn interval. A maintenance reset initializes a new cycle; it is not a report of a defeat.

Where the first estimate cannot be established because delay information is missing, leave the timing explicitly unresolved rather than assuming a zero or guessed delay. Players must be able to supply the missing information or recover tracking individually. Do not present an unresolved time as an expected appearance or send reminders based on an invented estimate.

Retain the provisional tracking and explicit non-appearance principles of section 4.2, useful notifications and individual timer recovery.

### 4.5. Ease of use

The bot must provide clear help for available actions. Everyday use must not require programming knowledge, hosting access or contacting the developer.

## 5. Hosting and operation

- The bot must be accessible in Discord and operate around the clock without requiring Irina to keep her computer on.
- Hosting and technical maintenance are provided on the developer's existing Hetzner infrastructure.
- The boss list, timers and settings must persist through normal bot restarts.
- The proposed organizational arrangement is for Irina to own the Discord application while the developer provides hosting and technical maintenance.

## 6. Initial version scope

The initial version addresses the needs of the current player group. Supporting multiple independent guilds or game servers is not currently a confirmed requirement.

Maintaining and displaying known game-defined appearance probabilities is in scope as informational catalog data only. These probabilities must not affect the calculation of estimated appearance times, notification eligibility, provisional cycle progression or explicit non-appearance handling. Automatically obtaining game data and calculating or predicting numerical boss appearance probabilities remain outside the agreed scope. The provisional continuation of timers described in section 4.2 is in scope; it is a simple scheduling assumption, not a statistical prediction.

The supplied source code is a functional reference, not a mandatory technical solution. The choice of architecture, technologies, specific commands, manual timer correction methods and access rules is defined in the current [specification](spec.md).

## 7. Success criteria

The product can be considered to have achieved its initial goal when:

- Irina can add a working bot to the intended Discord server.
- Players can independently configure the boss list, view estimated appearance times and register defeats.
- Players can see applicable known game-defined appearance probabilities when planning fights, distinguish them from unconfirmed timer estimates, and never see an invented probability for unknown data. Administrators can maintain these optional catalog values.
- The bot automatically warns players five minutes before estimated boss appearances.
- When a defeat goes unconfirmed, tracking continues automatically using the assumed-defeat delay (30 seconds by default, configurable per boss); all resulting provisional times and alerts are clearly marked as probable.
- Players can manually restore tracking after a missed boss or a boss that did not appear, and can replace provisional times with better information.
- Players can reinitialize all applicable boss timers together after maintenance using its actual end date and time; each first estimate uses its own post-maintenance delay, subsequent respawns use the ordinary interval, and unresolved timing remains explicit and manually recoverable.
- The bot operates in Japanese, uses Japanese time and does not require the developer's day-to-day participation.

## 8. Document authority

This document describes the current purpose of the product and its expected capabilities, not the implementation. It is the basis for the specification. The working product name is Noroshi (ノロシ), pending Irina's feedback.
