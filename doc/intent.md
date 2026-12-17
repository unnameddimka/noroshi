# Intent: Discord bot for tracking game bosses

**Status:** Approved by Irina on 2026-12-17. English translation of the approved Russian intent; the product requirements are unchanged.

## 1. Why the product is needed

Players need to track the next expected appearance of game bosses so they can gather in time to defeat them. The bot should relieve group members of maintaining timers themselves and reminding each other about upcoming boss appearances.

Source code for a bot has already been prepared with ChatGPT (Chappie), but there is no working Discord bot yet. Irina is generally satisfied with the proposed functionality. The primary goal is therefore to provide her with a working, accessible product, retaining the agreed functionality and allowing timers to be recovered after a boss is missed.

## 2. Target users

Irina and other players who track bosses together and communicate in Discord. The initial game server is サイハ2.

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
- Allow players to select a boss from a list or find it by name, including partial name matches.

### 4.3. Notifications

- Allow a Discord channel to be designated for notifications.
- Automatically send a notification to that channel five minutes before a boss's estimated appearance.
- Include the expected boss and its appearance time in the notification.

### 4.4. Recover a cycle after a missed boss

A player must be able to manually enter or correct the timing information for a particular boss and restart its tracking cycle if its previous appearance or defeat was missed, or if it did not appear at the calculated time.

Missing one boss must not prevent tracking other bosses or receiving their notifications.

The bot must not treat a calculated appearance as a confirmed defeat. If reliable information about the event is unavailable, players must be able to restore tracking manually when such information becomes available.

### 4.5. Ease of use

The bot must provide clear help for available actions. Everyday use must not require programming knowledge, hosting access or contacting the developer.

## 5. Hosting and operation

- The bot must be accessible in Discord and operate around the clock without requiring Irina to keep her computer on.
- Hosting and technical maintenance are provided on the developer's existing Hetzner infrastructure.
- The boss list, timers and settings must persist through normal bot restarts.
- The proposed organizational arrangement is for Irina to own the Discord application while the developer provides hosting and technical maintenance.

## 6. Initial version scope

The initial version addresses the needs of the current player group. Supporting multiple independent guilds or game servers is not currently a confirmed requirement.

Automatically obtaining game data, calculating boss appearance probabilities and predicting subsequent cycles in the absence of defeat information are outside the agreed scope. They may be considered separately if a corresponding need arises.

The supplied source code is a functional reference, not a mandatory technical solution. The choice of architecture, technologies, specific commands, manual timer correction methods and access rules belongs to the next stage: specification.

## 7. Success criteria

The product can be considered to have achieved its initial goal when:

- Irina can add a working bot to the intended Discord server.
- Players can independently configure the boss list, view estimated appearance times and register defeats.
- The bot automatically warns players five minutes before estimated boss appearances.
- Players can manually restore tracking after a missed boss or a boss that did not appear.
- The bot operates in Japanese, uses Japanese time and does not require the developer's day-to-day participation.

## 8. Approval

This document describes the purpose of the product and its expected capabilities, not the implementation. Once approved by Irina, it serves as the basis for preparing the specification. At the time of intent drafting, the new bot's name had not yet been determined.
