# Requirements and assignment policy

Historical design notes from the original collection study. For current placement behavior see [My handhelds](../../docs/my-handhelds.md).

Hardware labels in system lists use the catalog name, including the brand. Established names such as Super Nintendo Entertainment System retain their usual word order. Shared standards such as MSX and software platforms use their platform names. Short names, regional ES-DE names and folder aliases are searchable. The folder directory also shows ES-DE’s own labels for each source entry.

The master inventory is independent of this owner's collection. Evaluate a canonical system or a particular title on each destination, then choose a preferred home and useful overlaps. Preserve options to reserve a system or leave it unassigned.

## Owner's collection

| Destination | Environment for this collection | Role to investigate |
| --- | --- | --- |
| Anbernic RG SP, newer stickless model | Stock Linux | GBA and other digital-control games suited to a 3:2 clamshell. |
| AYN Odin 3 | Android assumed from retail hardware, frontend unknown | Widescreen systems with a viable emulator, starting with PSP. |
| Retroid Pocket Classic, six face buttons | Android with ES-DE | Fighting layouts, digital games and original near-square handheld displays. |
| Retroid Pocket Nova | Android with ES-DE | Horizontal 4:3 alternative, analog sticks and analog triggers. |
| Anbernic RG CubeXX | Stock Linux | Square libraries and vertical arcade titles where the image and controls fit. |
| Anbernic RG DS | Android assumed from retail hardware, frontend unknown | Reserved for originals requiring two independent screens. The two 640 × 480 panels support touch. Nintendo DS gameplay is demonstrated. |
| Future two-screen handheld | Model and OS open | Reserve independent-screen experiences. Check screen sizes, positioning, touch and emulator output routing. |
| Future 16:9 handheld | Model and OS open | Native widescreen experiences, including PSP candidates. |
| Possible 16:10 handheld | Purchase and role open | Evaluate its incremental coverage with the gap analyzer. A 320 × 200 framebuffer alone gives no preference. |
| Computer | Desktop or laptop, OS and peripherals open | Keyboard, pointer, specialized controllers and demanding games. Check a second physical display when required. |

Stock Linux describes the installed firmware choice. Its frontend, folder conventions, supported emulators and cores require a per-image inventory. The G350 and RG477V are reference models outside the current test collection. Installed build versions remain open. Owner-reported frontend choices are independent of factory specifications.

## Eligibility and ranking

The organization overview starts with display fit. Controller fit, performance and emulator support can each be enabled independently. Recommendation settings save the priority order locally. After hardware and enabled evidence gates, the highest enabled criterion selects its leaders and subsequent criteria resolve ties. Controller fit is advisory in a combined view. A controller-only view requires evidence of a usable physical layout or alternate binding. The two views recompute from the same evidence when any criterion changes. Best fit in a display-only view describes picture geometry. A deployment still requires a working runtime and resolved inputs and dependencies.

Controller profiles describe the original single-player controls. The standard gamepad reference has one D-pad, four face buttons, two clickable sticks, two shoulders and two triggers with analog travel. Systems can use any subset. A title-specific feature such as the PS4 touchpad is recorded alongside its base layout. A system with an unknown layout contributes no controller preference in a combined ranking. Browse the [profile catalog](../../data/controller-layouts.json) for the reviewed systems, sources and alternate bindings.

Every system eligible for recommendations needs a sourced controller assessment. Record the ordinary single-player layout, a documented emulator binding, or the reason controls depend on the game, cabinet or model. Expansions can share a host profile when they retain its controls. Collections, emulator sets and distribution services have no original controller of their own. Their playable entries carry the assessment.

Counts describe gameplay inputs. A D-pad covers digital joystick directions. An analog stick, rotary paddle, second direction cluster or controller keypad must be recorded separately when required. Start, Select and Pause are treated as ordinary system buttons and are outside the numeric comparison. Fit describes the listed gameplay controls. Optional accessories, title-specific features and emulator bindings are explained in the profile. A missing target specification leaves that input unverified. The catalog coverage test requires one assessment per eligible canonical ID.

The mapper compares the original arrangement where it matters. A Genesis three-button pad fits a four-button handheld, and a verified A–B–C row earns a closer fit. Its optional six-button pad is described separately. The N64 C cluster and the Virtual Boy’s second D-pad have documented right-stick mappings. Those mappings describe possible bindings and can require configuration in the named core. Title-specific motions, keyboards and arcade panels require their own evidence. New model imports retain available physical controls from the pinned handheld sources and leave ambiguous values unknown.

1. Resolve the game, system, media and presentation mode. Keep ambiguous titles pending. A platform default can supply a starting point for title-specific research.
2. Check physical displays. DS, DSi, 3DS and, by collection policy, Wii U require two physical screens even when an individual title has a workaround. Apply the same gate to dual-screen Game & Watch and dual-display arcade games at title level. Single-screen Game & Watch titles remain candidates. Virtual Boy display-fit rankings compare the emulator’s single-eye 2D presentation. A stereo recommendation requires separate evidence for the viewing setup.
3. Confirm a viable runtime on the installed OS, CPU architecture and firmware. Check essential inputs, BIOS and other dependencies. A generic launch route without model-level corroboration can be recorded as a test lead. A failed hard gate always overrides any score.
4. Rank eligible destinations by corrected geometry, usable image size, controls, consistent emulation, integer scaling and collection specialization. Form factor and ergonomic preference can break ties. Keep component explanations visible. Fixed score weights await comparison against actual play.
5. Choose at most one primary for an original system and configuration. Mark equally suitable, demonstrated devices as equal fits. In single-device view use inventory order for a remaining tie and allow an owner override. Record the reason with the assignment. Allow multiple secondary homes and title-specific exceptions. The two-screen gate still applies to overrides. Deployment requires validated gates.

When the owner enters their handhelds, the planned setup flow should identify shared characteristics and offer a reusable tie-breaker. The owner can rank the devices directly without giving a reason, state a preference for a group of systems, or leave the choice open. A preference scoped to a system or group takes precedence over the general order among eligible devices. Show which preference decided the assignment and let the owner revise it once for all affected systems.

For example, an owner might favor the RG477V for older 4:3 systems and reserve the Pocket Nova for newer, more demanding systems. This describes how the owner wants to use the collection. Record emulator viability and measured performance separately for each system and device.

| State | Meaning for a future manifest |
| --- | --- |
| Primary | Preferred home. Include in the proposed default plan after resolving gates. |
| Equal fit | Multiple devices have demonstrated this system and fit the evaluated criteria equally. In strict mode the owner can override the automatic choice. |
| Candidate | A proposed placement awaiting review. |
| Try first / Alternate trial | A starting device for validation. The evidence, game conditions and any required checks remain visible in the review. |
| To test | A lead to pursue, visible in the matrix and evidence view. It does not participate in single-device selection. |
| Secondary | Additional home alongside a current primary or two equal-fit choices. A fallback or reservation alone does not establish a handheld overlap. Include only when overlap is enabled. |
| Conditional | Name the condition, such as a per-game key map or attached peripheral. Require opt-in and satisfaction of that condition. |
| Reserved | Hold for a suitable future environment. Generate no copy operation. |
| Excluded | Ineligible on this target. Show the reason and omit it from deployment. |

Unknown is an evidence state. It must stay distinguishable from a policy exclusion. A computer fallback can itself have unknown or inadequate hardware. A split-screen layout, screen swapping, picture-in-picture and a powerful single display all fail the independent-screen gate.

## Practical inputs

Record digital directions (including four-way restriction), action and shoulder counts, simultaneous chords, analog sticks and triggers, touch/stylus, keyboard, mouse and title-specific peripherals. Count comfortable actions during play. A theoretical mapping that requires releasing the movement control to reach a frequent action can fail the gate.

- Ordinary joystick and fire inputs can qualify a microcomputer title for a handheld. A small number of stable bindings can cover start, function or menu keys.
- Occasional virtual keyboard, mouse emulation or per-game modifier chords make the match conditional. Record the actual binding, frequency and test result. Touch is useful only if the runtime exposes a usable pointer.
- Continuous typing, dense simultaneous commands or frequent switching to the virtual keyboard favor a computer. Other titles from the same system can still qualify for handhelds.
- Distinguish console derivatives such as Amiga CD32 from general-purpose Amigas. Treat ports on different original systems as separate game releases with separate input profiles.
- For arcade games record cabinet controls, players, rotation, screen count and board. Six face buttons help Street Fighter II. Pac-Man needs usable four-way movement. Trackball, rotary stick, spinner, twin-stick, light gun, pedals and steering require individual evaluation.

## Scope

Cover consoles, expansions, handhelds, dedicated games, mobile runtimes, fantasy consoles, microcomputers, arcade boards, interpreters and ports. Preserve obscure and newer platforms even when practical emulation is unknown. Prioritize computers with substantial gaming libraries for full display/input research. Keep preservation-oriented entries discoverable. Ownership of a title, a system's historical existence and its emulation status are separate facts.

## Handheld research and placement decisions

Each hardware or software-platform research record identifies a canonical entity, its searches, and the results. Each finding identifies a handheld model, source and evidence level. Reported tests distinguish success, limited results, failures and unclear outcomes. Firmware documentation and port listings retain their own evidence levels. Missing documentation or gameplay is recorded as an open question. An unsuccessful search does not establish incompatibility.

The build joins these records to exact owned models. If a newly owned unit uses a local nickname, its optional `research_model` can identify the recorded model. A compatible published run on a newly added model can suggest a conditional placement. Device-specific limitations, firmware, touch, peripherals and library coverage still apply. The computer and future-device reservations are evaluated independently.

Reviewed promotions to primary, overlap or equal fit require a successful report for the system and model and an explicit rationale. Their evidence can describe another unit on the same platform. Owner validation, ES-DE launch verification and approval to deploy remain separate from the recommendation. The generated review retains original proposals and cites the sources used for each change.
