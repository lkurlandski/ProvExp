# Writing: the reaction log

What the user said about real drafts, newest first, as close to their words as possible. This is the record the
`paper-prose` skill is built from; it is evidence, not a list of rules. Read the entries for the passage at hand and
the ones before it. (Until 2026-11-09 this file also held "tendencies" for style: habits to ration, techniques,
organization, layout. They are archived in `docs/archive/paper-prose-2026-11-09/writing-spec-tendencies.md`, with the
old skill and reader model.)

Each entry: what was shown, the verdict, the specifics, and, where it helps, what it seemed to imply at the time.
The "implied" notes are earlier readings, not instructions; several of them were later shown to be too broad.

## Reaction log

- **2026-12-10, session 126, §6's lead and Setup, two rounds.** First read (of session 125's text): the lead leans on
  section references (give them in order, in parentheses); "Stop constantly writing 'Gimenez et al.' everywhere. It's
  like you have a crush on them"; summaries "not flow smoothly". *Detectors*: "it's not necessary to state that we're
  training 'with one seed'"; the threshold sentence "a super confusing and indirect way to state something very
  simple"; "derived" detectors and a "derived detector" "a really, really, stupid naming convention"; "The paragraph
  has no structure"; still unclear what the ten are. "They are black-box.": "Fragment". Toolkit paragraph's end "50%
  shorter or cut. I feel like a broken record". *Our edits*: "still a complete and utter mystery as to why this
  subsubsection exists". Second read (of Claude's new text): "I'm starting to feel hopeless ... Everytime we try to edit
  this section, it feels like you just make it worse than before. You repeatedly disregard my criticisms and make
  adjustments I didn't ask for." Lead: "failing to make these sentences feel like a cohesive story rather than an
  enumeration. If you cannot tie them together properly ... enumerate them explicitly". *Dataset*: "I didn't ask you to
  completely rewrite the paragraph. You should have simply adjusted the current version ... demonstrably worse.
  Revert". *Detectors*: "horrible. Five out of six of the paragraphs have three sentences or less." *Attacks*: "very
  good. Let's put it all into one paragraph". Attack setup: "quite good. Let's name it 'Attack Procedure'". A Setup
  lead of one sentence: "If this is all we're saying here then we should delete it, obviously." Attacking each
  detector on a different subset of the malware "doesn't seem like a good methodology" (Table 3 now counts the same
  1,000). Third version: "Okay, I'm going to accept this for now."

- **2026-12-09, session 125, §6's lead and Setup, first read since the refactor.** Overall: "not terrible", "a lot
  of comments". Mid-read the user asked whether 6.2-6.4 "really ask valuable research questions that security
  practitioners care about"; Claude proposed reframing the headings around practitioners' questions and reordering 6.2,
  then, asked for assurance, defended it. Verdict: "I don't approve. I don't think that you've really thought about it
  carefully. It feels more like you're more interested in jumping around and burning tokens than really making good
  progress on the research." Comments: title "falls flat", "too boring", doesn't say what the section provides
  (accepted: *Attacking Detectors Built from Each Source*). Lead: "We find that every source misses directions" is
  "sharp and awkward"; "got some wrong" "way too informal"; the second half "has no flow ... just a list of
  sentences. The writing needs to glide." Claude's first redraft: "This is LLM slop. Please humanize it." Setup wanted
  a short lead. *Dataset*: keep the name, keep it on the files, more detail ("What kinds of PE files (Win32, Win64,
  Dot_Net)"). *Detectors*: "very long ... too difficult to follow ... I can't even really review it properly" (split,
  trim, or bold; "the choice is yours"). *Attacks*: wordy first sentence; are the attacked files the same for every
  detector; names mixed with descriptions; "ugly ':'"; "I don't like the footnote"; say black- or white-box; MAB's
  "most often" "seems a little dishonest" since we don't run the full attack; "for an attacker who knows the detector"
  restates white-box "in a weird way"; prefer names of things to authors' names; "unless we state otherwise" unclear;
  the three attack paragraphs should share one structure. *Counting evasions*: "We write every output to disk" is
  "trite"; the donor sentence misplaced; "three simple sentences". *Edits*: "a terrible job at explaining what its
  purpose is", not part of the setup; is it necessary; how are edits different from attacks. After two old/new rounds:
  "Please apply them all. I tire of this." Implied at the time: on a read, answer the comments and apply; do not
  open structural questions the user only wondered aloud about, and keep the review rounds few.

- **2026-12-09, session 124, §6 replanned top-down (story, headings, paragraph plan; no prose read).** The story:
  "Yes, that works. Please continue." The headings and the title *What Each Source of Directions Misses*: "Yes, please
  proceed." On the paragraph plan: "Please carefully review the plan once more before proceeding. Are there any parts
  of it that feel weak or parts that we should discuss? Overall, are you confident about it?" Claude's second review
  found that the plan had moved *Checking the computation* to the front of Setup, against decision 10 and the order
  approved in session 121, and had pushed a uniform "gap before attacks" order onto paragraphs where it was forced;
  it also dropped a low-value trim and added a missed caption repetition. The revised plan: "Yes, please proceed."
  Implied at the time: a plan deserves Claude's own skeptical pass against the settled decisions before it is shown,
  and a pattern found useful in one paragraph (PV) should not be imposed on every paragraph.

- **2026-12-09, session 123, the new §4 (*From Sound Directions to Robust Detectors*), first read.** Overall: "This
  is really good. I'm very happy." Process: "adopt our standard revision process for this. You propose the
  modifications, I make small comments, then you adjust." Verbatim: *Title:* "What about 'From Sound Directions to
  Sound Detectors' as a title? Or 'From Sounds Directions to Robust Detectors'?" (chose the latter, read as *Sound*;
  "Does it fit on one line, though?": it does). *Par 1:* "The first sentence is a bit of mouthful. Simply or smooth it
  out." "The second sentence is really indirect and unessecarily complicated, e.g., 'A detector decides by its score'
  says nothing substantial and is hard to parse." "Considering how short this section is, I don't think the third
  sentence is nessecary. I think the section can just do what it needs to do. Maybe cut this and merge with the next
  paragraph?" *Par 2:* "I am concerned that we still aren't citing the right paper. This is essentially the idea of a
  monotone classifier for robustness, right? Who was the first person to come up with that idea? Was it really
  Incer?" (answer: Incer et al. claim to be first to use monotonicity for a security property; kept with Gimenez
  et al.) "'as the following corollar ...' ---> 'as stated below'. Then state the bit about the corollary's proof
  after the corollary." *Par 3:* "Let's smooth out the start of the sentence, e.g., 'As a consequence, ...'" "Add
  something like 'the corollary follows from Proposition 2, a full proof is available in Appendix'." *Par 4:*
  "delete the 'build it the same way' bit. That much is obvious. Otherwise excellent." *Par 5:* "I wonder if we can
  design a modified form of EMBER features that are more robust by trying to work around the two-sided stuff? Write
  this down somewhere in our docs as an idea to consider." (PLAN.md) "'and we can train the detector on the sums...'
  --- do we actually do this in the experiments? Its sounds like an interesting direction to persue." On Claude's
  rewrite: "This might actually need some more work. Right now, I prefer the original version. I think I have to see
  where this comes up in Section 6 to know what the right way to present this is." (TODO left in the .tex.) *Par 6:*
  "'The construction' is confusing. Clarify this." "'The construction takes any direction table' has a whiff of
  LLM-speech." "'Adversarial training writes down no table' ---> 'Adversarial training doesn't record a direction
  table'." "What is the point of this paragraph? I like it, don't get me wrong, but like what does it communicate?"
  On the rewrite's opening "A defender need not derive the table.": "First sentence feels a little LLM-generated.
  Otherwise, pretty good." *Par 7:* "Second sentence is too complicated. Simplfy the language or break it up into two
  sentences." *Process, same session:* on Claude opening with a defense-paper analysis: "I'm disappointed. I never ask
  for you to re-evaluate the direction of the manuscript." On Claude backing a placement without weighing it: "You've
  jumped straight into the recommendation but it seems like you didn't carefully evaluate the placement."

- **2026-12-09, session 122, second pass on the lead and 5.1.** Verbatim: *Lead:* "'we can build a detector that the
  edits the table accounts for cannot evade' is a mouthful." "The 'From any direction table...' and the 'In this
  section' sentences are repetative." *5.1 par 1:* "'as Incer...' --- just reference the work with \cite{} instead of
  spending a dozen words sucking the authors' cocks." *Par 2:* "The 'Gradient-boosted trees...' sentence is just so
  bad. If this is even nessecary, just say something simple, more like 'GBDTs, MLPs, and linear models can all be
  learned with monotone constraints.'" "I think we should just delete this paragraph entirely and place the
  definition and the corollary right next to each other. 5.1.1 can do a little more work to lead into the two ideas at
  once. Alternatively, we could just merge the two together into the corollary and call it 'Robust Monotone
  Detectors' or something." *Par 3:* "I don't know I just feel like this is a distracting. Maybe we should just delete
  it." "Actually, I think the first idea can be placed in the following paragraph, albeit more briefly. The second
  sentence just summarizes the corollary and can probably be deleted."

- **2026-12-09, the user's third read of §5 (session 122), preliminary: lead and 5.1.** Overall: "what I'm most
  concerned about right now is how awkward and unpleasent it is to go from the 'From Directions to Detecors'
  subsection to the 'Setup' subsection." Verbatim: *General:* "Section title is unsatisfactory. Its too vague and is
  largely uninteresting." "Going from 'From Directions to Detecors' to 'Setup' feels terrible." *Lead par 1:*
  "Elsewhere in the paper, we used the term 'direction table' not 'table of directions'. Be consistent, please."
  "Also, we can produce a direction table from the other sources? That was not obvious to me. Please add a small
  amount of clarification." *Lead par 2:* "First sentence needs a small transition, e.g., 'We find that...'." "Do you
  think that the lead would be more effective if this paragraph was merged with the first?" *5.1 general:* "a lot of
  this subsection feels purposeless. Or that it repeats itself." *Par 1:* "Is this really Gimenez's original novel
  finding? I kind of doubt it." "I still feel like the transtion into the definition is weak." *Par 2:* "Same here, I
  feel like you don't effectively bridge the gap between the prose and the corollary. Maybe I've got this all wrong
  and we shouldn't try to make this flow super smoothly. I'm not sure." *Par 3:* "'no attack to be run', 'no
  adversarial examples to ve created' --- You're still struggling with passive voice, which is frustrating because
  I've called you out on this about a dozen times by now." *Par 4:* "These statements need to be scoped and hedged
  appropriately. 'Robust detectors' can be 'built' a million different ways. This is just our way of doing it."
  Response (Claude): lead merged; 5.1's repeated limits cut; the idea credited to Incer et al.; formal statements
  get one-sentence lead-ins that say what follows; 5.1 ends by listing what each comparison needs, in Setup's order.

- **2026-12-08, the user's second read of §5 (session 121): the refactored lead, 5.1 *From Directions to Detectors*
  and 5.2 *Setup* (block 1 of the restructure).** "Good start." Verbatim, by paragraph: *Section:* "We need a stronger
  section title." *Lead par 1:* "Change the last sentence to 'In this section, we build such a detector for each source
  and compare it...'" *Lead par 2:* "This has a hint of LLM-y-ness. See if you can make it feel a bit more human.
  Otherwise, its fine, albeit a little lengthy." *5.1 par 1:* "We need a better transition into the definition."
  *Par 2:* "The 'Many kinds of model' paragraph would work better without a colon. It also needs a transition into the
  corollary that follows." *Par 3:* "Let's highlight the fact that we don't need to actually run an adversarial attack
  or create adversarial examples. Cite keane lucas's work to argue that adversarial training in this domain is costly
  due to creating the examples." *Par 4:* "'A direction table from any source becomes a dector in one way' is a very
  awkward and ambiguous way of saying what you're trying to say." "'the source says' --- what is 'the source'?
  Confusing." "Where is the PV citation?" "Maybe we're mentioning the defenses too early here?" "Yeah this entire
  paragraph just feels off. Reading it, I don't know what you're trying to communicate to me. Maybe the plan for the
  paragraph is fine, but the implementation is piss poor." *Par 5:* "'so it serves as the yardstick for both' --- I
  don't actually see why this is the case. I understand the first half of the paragraph, and the last sentence, but I
  don't understand this connective tissue." *Setup par 1:* "Don't phrase this as 'Our copy'. Just say something like
  'We use a subset of the PE files in EMBER-2024 that are 4MB or less in length, approximately XY% of the original
  corpus.'" "Naming this section Dataset would be more standard. Your call." *Par 2:* "I feel like we still haven't
  clearly explained ERDALT or PV yet. Here feels like the chance to do it, but the first sentence mentions ERDALT in a
  very offhand manner." "Passive voice, again, is rife." "Unresolved \ref here, I think." "Dude what the fuck is going
  on here with the two different thresholds? This is unintelligble. I've told you so many fucking times before: just
  because Gimenez did something doesn't mean we have to. Their paper is a piece of trash in a no name journal that no
  one gives a fuck about. If need to rerun all the experiments, then so be it, but this needs to be fixed."
  "Paragraph completely fails at explaining the different detectors used in the experiment. Like utterly fails. The
  reader has no idea what PV or ERDALT are." *Par 3:* "'An output counts' --- passive voice." "I don't know but this
  paragraph feels like its sneaking information in without being explicit about what its trying to present. Right
  now, it just feels like a ton of caveats and reporting on edge cases. I feel like you should just say what you're
  trying to say. Like if this is supposed to report the rules of the attack then say that..." "Maybe this should go
  after the next paragraph." *Par 4:* "'and from which Gimenez et al. [18] learn their defense' --- feels distracting
  to me and not relevant." "The description of the budget and stuff feels weirdly distant. Is this what we did or is
  this what they did? Be clearer about the fact that this is OUR setup." "'We write their edits with our own code...'
  feels like it should belong in an appendix or footnote, not the main text." "I think we should either have one
  paragraph per group of attacks or put all three together in one paragraph. Your call." *Par 5:* "Passive voice
  issues, but otherwise fine." *Pars 6-7:* "Please adjust based on my other feedback."

- **2026-12-08, the user's first read of §5 (session 121), stopped after the lead and 5.1 *Files and detectors*.** "I
  don't think its worth my reading the rest of the section." "At a micro-level, this isn't as awful as section 4 was
  after you first wrote it. However, at a meso-level, things are pretty abysmal --- way worse than section 4 was when
  we started reviewing it ... I'm going to assume [the macro-level organization is] pretty weak too." Cause named:
  §4 had rounds of brainstorming and reviewing its organization before the granular review; §5 had not. Lead par 1:
  "What does it mean to 'build a detector on a source'? This sentence is unclear." "the reader is missing the required
  knowledge ... Thus far, the manuscript hasn't discussed how the ideas from section 3 and section 4 interplay with
  classifiers or defenses." "Yeah, this paragraph is crazy. The middle part between 'A source can be wrong' and 'from
  the derived table on the same features' isn't horrible, but suffers from the issue mentioned above. The end of this
  paragraph is a crazy topic shift that comes out of nowhere." Par 2: does monotonicity apply beyond GBDTs (broaden the
  last sentence); "'reading no feature marked both' feels a little like LLM-speech"; needs a transition into the
  corollary ("..., which we formally state below"); "Should monotone be a definition?" Par 3: no huge issues. Par 4
  (the findings preview): "a powerful paragraph, but its not used effectively by the lead. Its just kind of stated as a
  lonesome one-off list of facts"; "the lead is so ineffective on the whole that I can't even tell if this paragraph is
  even worthwhile having here." 5.1 par 1: "First two sentences are overly verbose and complicated. Just state the
  facts plainly and simply." "Why do we have two thresholds here?" "Tons of passive voice everywhere. Its horrible."
  "This paragraph has some of the worst organization I've ever seen in my life."

- **2026-12-08, the last §4 patches (session 120).** Lead purpose clause "To protect a deployed classifier against
  evasion": "No. This invests entirely in the 'protection' standpoint." (Approved: "To reason about evasion of a
  deployed classifier".) An earlier "To compute what an attacker's edits do to the features of a real detector" /
  "To use these results against evasion of a deployed classifier": "I prefer the spirit of the broader alternative,
  but I'm still not very fond of the exact phrasing." 4.4's two consequences: "Can we actually present both (a) and
  (b)? They each offer a valuable perspective ... take care to making the writing smooth --- don't just copy and paste
  the two as-is"; then "Can you make this a little shorter?" (85 -> 57 words: approved). 4.3: "I don't think the first
  sentence needs that comma." Overall: "Both are approved! Great work!"
- **2026-12-08, the patches from the second read of §4 (session 120).** "Excellent work." Uncommented patches accepted
  as-is. Lead par 1: "Nice. Add one little clause at the start of the second sentence that captures purpose, i.e.,
  something akin to 'To do [something useful with machine learning], we must...'." 4.1 par 2 (ratios): "This solves the
  problem, but does so using a lot more words than I would have thought necessary. Its strange that you're struggling
  so much with something so simple ... acceptable." 4.1 overlay: "'none of them is the correct one' is an utterly
  unacceptable way of phrasing this that completely disregards the spirit of my original criticism"; gave "The PE format
  does not unambiguously define where the overlay begins, so parsers use their own heuristics." 4.2 par 1: "'which we
  define in the problem space' is a stupid way of phrasing this"; gave "We follow the problem-space
  functionality-preserving evasion setting common in prior work~\cite{}". "'Their capabilitiy is broad.' Is a good
  example of the choppy fragment pattern you've been using a lot. Make a note of this pattern and try to avoid it."
  4.2 par 2: gave "The operations we consider primarily edit the file's structure or add functionally inert content,
  leaving the core program and functionality unmodified." 4.3 par 3: "'these positions' is confusing"; "Clarify why
  'the item table does not record this'. Right now, it sounds too much like a weakness or oversight, which is not the
  right interpretation." "Otherwise this is a huge improvement." 4.3 par 4: "'our signature does' is unclear ... Perhaps
  this sentence is too long and complex?" 4.4 par 2: "add a sentence about the practical consequences of this? Its a
  limitation and I think we should try to briefly address it right away." "'Most published attacks' would be a safer
  way to phrase this idea." "Can we try to connect 4.2 to section 3?"
- **2026-12-08, the user's second paragraph-by-paragraph read of §4 (session 120).** General: "This is a significant
  improvement over the previous version. I think we're one round of feedback away from being at the point where we have
  an 'adequate' rough draft." "I appreciate the improvements you've made with regard to narrative: connecting the
  subsections together, transitioning between them, and making the section feel important in the broader scope of the
  paper. For example, the first, third, and fourth subsections all start by referencing the part of the framework they
  implement directly ... Any other small rhetoric devices you can think of to improve upon this are appreciated." "We
  can accept an additional 100 words without any sweat." Lead par 1: "'real one' is very informal and slightly
  unclear. 'takes decisions' is a strange way to describe the idea that the implementor needs to map constructs from
  the framework into practical scopes." Second sentence's first clause "a bit wordy ... a more abstract explanation
  with less detail." "'This section makes these decisions' is passive. Switch to active." Par 2: first sentence "a
  little tiny bit abrupt" (suggested "The task we consider"); asked why "data directory" is italicized; "'the debug
  data' should just be 'debug data'"; "certificate table" defined with "certificate" is "a little circular." 4.1 par 1:
  "'Every form of readout in Table 1 occurs.' feels a little abrupt ... I'm even thinking about deleting it." "'Our
  instrumented extractor computes' feels a little off ... something more like, 'we modified the original EMBER-2024
  extractor...'" The sums-as-features sentences "read fine by themselves, but they feel slightly out of place";
  open to leaving, a transition, a new paragraph, moving, or deleting. Par 2: "'only needs to be computed in a different
  order' is close. Just make it explicit that recomputing it makes it a valid sum-then-readout feature. Right now, the
  reader is left to infer." Asked whether the section-size ratios are a group or one feature. Par 3: first sentence "a
  very awkward structure"; "Don't refer to our method of finding an overlay as 'the natural one'. There isn't a formal
  'right' way to find the overlay. THAT is the reason why we can chose one over the other." A contender for the
  appendix later, not now. 4.2 par 1: "make it clear that we follow the problem-space threat model from Pierazzi";
  "make it clear that we're aiming for a very broad and expansive set of perturbations which is in contrast with
  perturbation sets used in other work"; remove the tables-hold-nothing-secret sentence; "'What we limit is how the
  attacker may change the file' feels awkward ... make this sound LESS like a limitation or a 'weakness'"; the final
  sentence "can be accomplished with much fewer words and it doesn't need to be its own sentence." Par 2: the end of
  par 1 and start of par 2 "need to be considered jointly"; the first sentence "conflates a generic attacker's
  objective with the operations WE consider"; "'We add two' and 'make an operation of its own' are two different ways
  of saying the same thing in the same sentence." Par 3: "still jumps the gun on ideas related to monotone detectors
  ... The core idea is simple: the larger the threat model, the more the defender needs to defend against, the more
  restrictions the defender needs to place over the classifier, the weaker the classifier is." "Again, you have failed
  to adequately justify the motivation for dividing the operations into tiers. Considering your repeated failures on
  this matter, I suggest just removing the first two sentences entirely and just state plainly 'We split the
  operations into three tiers'." "'We derive a table for each.' is abrupt and unpleasant. You need to stop doing this.
  You just make these weird fragmentary statements in the middle of a paragraph without any regard to how it reads."
  The last two sentences need a better transition or removal; the packing paragraph then needs a transition. 4.3 par 1:
  "Good." Par 2: "'We need it' --> 'We need this'"; reference the table again for the overwrites and the entry write.
  Par 3: "What do you mean by 'positions'? This entire subsection reads beautifully, but at certain points its a
  teensy bit fast-paced and succinct, causing me to have to reread things." "'The instrumented extractor therefore
  also records' --- Again, make this active." Par 4: "what does 'ours' mean? Our signature? Our threat model?"; the
  three errors "are a list ... Either add a transition, or use a technique like 'three errors might occur: blah;
  blah; or blah'." 4.4 par 1: plain-layout examples "a little confusing. I'd rather just give one or two of these
  examples and explain them with more detail. The rest are given in the Appendix." Par 2: "We need a bit more of a
  transition"; "'Nearly every file it leaves out is incomplete.' --- what does this mean? Confusing." "This whole
  paragraph is too confusing. I can't understand it at all."
- **2026-12-07, 4.3 and 4.4 rewritten from the feedback (session 119).** Not read: "reading the new 4.3 and 4.4 is too
  much for my brain at the moment. I think you have enough feedback to update these two subsections as you see fit, so
  go ahead and commit them. We'll conduct another round of paragraph-by-paragraph feedback tomorrow." "I'm hoping
  you're able to a learn a bit more about how I like you to write based on the extensive feedback I've provided.
  Perhaps in the future you can write the prose closer to the way I want things on the first try." Asked whether an
  automated revision of §5 with minimal oversight would be productive, given the context of this session.
- **2026-12-07, the first patches to the lead, 4.1, and 4.2 (session 119).** "Are you sure this is only going to add a
  hundred or so extra words to the section? It feels like more than that. Otherwise, this seems pretty good." (Measured:
  +71.) Lead: "Good. No comments." 4.1 par 1: "The 'We instrument the extractor so that...' sentence is overly complex
  and can simplified." "The last two sentences of the proposed paragraph 1 are a unclear to me." 4.1 par 2: "'fits once
  its rewritten' does not make it as clear as it should that the problem is solved." "'We drop them.' Is incomplete. It
  would be better to incorporate this into a neighboring sentence." 4.1 par 3: "Clarify that the locating overlay isn't
  part of the PE spec. and that you need to use a heuristic." 4.2 par 1: "I still feel like this is starts off the
  subsection too abruptly. Construct a transition from the previous subsection or from the section lead"; "The previous
  version said we didn't make any assumptions about the attacker's knowledge. I don't care what we say, I'm just
  pointing out that this seems like a difference"; "I'll need to see what this looks like in the broader context of the
  subsection." 4.2 par 2: "Seems like an improvement, but I'll know for sure when I re-read the whole section." 4.2 par
  3: "First sentence uses 'defend' and 'defender', which is a little crude." "'a larger one cost more' --- its not clear
  what 'one' is here?" "Maybe breaking the first sentence up could help." "You still have [not] directly stated why
  we've decided to split the threat model up. The reader is left to infer the reasoning." "'The split follows what
  happens to the content of the original file' is confusing as hell. The verb 'follows' here is particularly
  problematic." 4.2 par 4: "Pretty good, but it can be even shorter." Then: implement, and give a similar list for 4.3
  and 4.4; the user re-reads the whole section after.
- **2026-12-07, the user's paragraph-by-paragraph read of §4 (session 119).** General: "The first two subsections are
  not horrible, but they are a long way from being a remotely adequate rough draft. At a macro-level, the structure,
  organization, and narrative seem sufficient. At a meso-level, some paragraphs need work to clarify their purpose and
  improve their role in the context of their subsection. At a micro-level, numerous sentences are unclear,
  grammatically awkward, lack transition and flow, or sound like they were written by ChatGPT-3.5." "The latter two
  subsections are more problematic. Both the meso- and micro-level aspects of these subsections are pretty absymal."
  "I worry that the reader might not be able to fully appreciate the details because they might not have a good sense
  of why the section exists in the broader context of the research. For now, I think it's okay ... We'll need to take
  care that this section is sufficiently well-motivated as a prerequisite to section 5." Lead par 1: "leaves to an
  instance", "An instance supplies" "feel a little passive and distant and don't sound like something a human would
  write." 4.1 par 1: "robotic, e.g., 'fit the form', 'the value of a single part', 'sum of its own' ... We need a bit of
  humanization." "too much jargon being thrown around haphazardly ... what are 'parts'? The terminology we introduced
  as part of our framework needs to be used with care and intention; at times, it feels like you're using some of these
  terms to refer to their common-place meaning, not their formal meaning." Last sentence: "I don't have any idea what
  the hell it's talking about"; its colon "falls into a similar pattern which I do not approve of." 4.1 par 2: "starts
  out kind of jarringly, and somewhat contradicts the previous paragraph"; the first three sentences are "stated as
  separate units rather than as a flow of ideas"; "AI-sounding phrasing here such as 'kept with the direction both',
  'says nothing'"; "a very drawn out, roundabout way to explain a very simple concept." 4.1 par 3: "The second sentence
  is completely unintelligible." "Does Appendix D list more changes than what we currently described? Make it clear."
  4.2 par 1: "The first sentence is LLM slop. It literally means nothing." "It's not clear what the paragraph is trying
  to tell the reader." "Bad colon usage. This would be an acceptable place to use an em-dash. Please stop doing this
  with colons." 4.2 par 2: "feels abrupt, like it pulls Table 2 out of thin air"; "Why are you introducing Table 2
  first and the threat model second? Discuss the threat model first, then mention 'the fourteen operations are given
  in Table 2'"; "possible that this paragraph is OK and that the horridness of the first paragraph simply sets it up
  for failure." 4.2 par 3: "'more features its table lets move' smells like AI. I think you have a weird habit of
  assigning human-like qualities to objects or concepts, i.e., the table 'lets' it move. This is okay in small doses
  but you do it constantly and its annoying." The Corollary 1 sentence: "keep the price about defense more abstract.
  The reader should be able to understand." "The description of the levels is good, but we could benefit from a bit
  more of a justification for why exactly they were split along these particular lines." "I think you've just
  replaced all the em-dashes with colons in an effort to make the text look less AI-generated. That is stupid." 4.2
  par 4: "'marks the edge of our threat model' smells like AI. so does 'items survive it'"; "jumps a little too
  headlong into the monotone detector ideas. We've decided to move this to section 5." 4.3 par 1: "The first sentence
  can be simplified and clarified ... a plain-language explanation"; "unwarranted colons"; "Make it more explicit what
  each of the two sources are. For example, 'the first is' or 'the second is'"; "Ours has two sources" -> "something
  more active and intentional"; "I don't understand the entire paragraph starting from 'The rest is read from...'";
  "'Population' is mentioned too early here ... Do we need to mention it here?" 4.3 par 2: "The first sentence is a
  good example of when a colon is acceptable and effective. The second sentence is a good example of when a colon is
  not acceptable and ineffective." "The first sentence is very challenging to understand." "I have a very high-level
  idea of what this paragraph is intended to communicate, but good God, it does a terrible job at it." 4.3 par 3: "doesn't
  really have a proper transition, so I don't really understand why its exists"; first sentence: "the same sentientness
  issue"; "I don't understand the three 'ways this could go wrong' ... Think carefully before editing this on whether
  there is legitimately a problem or not." "the last two sentences here really overrely on forward
  referencing/referencing other parts of the paper. It just feels weird." 4.4 par 1: "The first sentence is great. The
  second sentence is terrible. What the heck does 'Ours' in this sentence mean? It also smells like it was written by
  an LLM." "The third sentence is grammatically incorrect and doesn't make any sense." "The fourth sentence passively
  introduces something important ('plain') but does not give nearly enough emphasis to the idea." 4.4 par 2: "super
  awkward. Like what detector do you speak of? What dataset? The entire paragraph feels like it's talking about things
  that the reader hasn't read about yet. There was a similar problem in the previous subsection but this is much more
  severe." On the method: "You're welcome to group similar points together and propose multiple patches at once."
- **2026-12-07, the cut of §5 toward 4,000 words (session 118).** Asked for it before their own review: "I think we
  should try to take a pass at shortening section 5 before I start my human review ... Its okay if we're unable to
  meet the target. We'll just see how close we can get." On the items: "Let's take all of the Part 1 cuts without
  the ⚑. We can take a more aggressive pass after my review." (Sixteen redundancy and tightening items taken; the
  four ⚑ sentences and the nine whole-passage cuts deferred.) Next: "paragraph-by-paragraph feedback on section 4".
- **2026-12-07, the two ⚑ items of the automated round (session 118).** On D.1's section-size rewrite repeating 4.1:
  "How egregious is the repetition. Its okay to repeat a sentence (maybe two) in the Appendix. If we're repeating a
  whole paragraph, that is less acceptable. Make a decision based on this." (One sentence: kept.) On 5.2's forward
  reference from Severi et al. to 5.3: "The answer to this boils down to whether the forward reference is helpful or
  not." (Kept: it is the only link from Severi's hand error to a defense that trusts such features.) Then asked for
  the word count of every subsection against its planned budget, to decide on more cuts.
- **2026-12-07, finishing the updates to §4 and §5 (session 116).** On the working method: "the best way to collaborate
  is to have you write (it will be terrible) then the two of us execute a details review and revision process to make
  your writing passable. So if you think what you've written is good and that its an important and valuable part of
  the manuscript, then go a head and put it in." On the PV sample-size text and the step-2 to step-4 updates: approved
  "without too much additional thought"; "I like to do a full review, section-by-section. Once we're done updating 4
  and 5 we can move on to reviews."

- **2026-11-24, organization and review step 1: 4.2, Table 2, 5.1 *Attacks* (session 113).** On the content map:
  agreed to most placements; Table 2: "The table is a mess. Think about the best course of action more deeply before
  making a decision"; on the entry write spread over seven places: "This is clearly a mess"; "Try not to overwhelm the
  reader with too many forward/backward references, if possible." Table 2: "Make sure that we cite the first work that
  proposed the operation." On the rebuilt 4.2 ("Nice"): "'keeps the program running' is a weird choice of words."
  "Let's not describe the Anderson paper as the 'first of them'." "Its obvious that the table cites the relevant
  work." The two added operations are "really moreso necessary additional steps to facilitate an existing edit ...
  We're really just factorizing a more complex edit as necessary. This should really only require one additional
  sentence, I think. Don't go crazy with the explanation." "Just say 'have led numerous anti-virus...' instead of
  '34'." "I think we need a little more explanation about how these things connect to parts of the framework. For
  example, in paragraph three, a slight elaboration on how why the tables overlap." Then "Mostly happy. 'section
  header'? Do you mean 'section table'?" On 5.1 *Attacks* (first revision): "The 'which we count only after...' rule is
  a little unclear. I think we need a separate sentence explaining the rule more clearly along with why we need the
  rule." "The second sentence is abrupt and unpleasent. Rewrite this more smoothly (don't use the colon)." "I have no
  idea what you're talking about when you say 'so that no test file is in the attacker's hands'." On the toolkit: "They
  are all from the same source and their simple. That's enough of a justification to group them together." "The second
  paragraph does not make it sound like our attack selection criteria are very good. I think we can tone down some of
  the language a bit." "The third paragraph seems okay." "I think we're going to want to reassess our experimental
  methodology at some point, but in the mean time, just try to improve this section in its correct form." Final:
  "Okay seems reasonable."
- **2026-11-24, the user's read of 4.2 *Threat Model* (session 112).** On the original: "The first paragraph has
  several awkward language structures. The start of the very first sentence, for example, is very strangely written.
  The second sentence has the same weird colon pattern we discussed earlier. The third sentence's colon is fine,
  though." "More significantly, the first paragraph has an unclear role and purpose. It feels more like a part of a
  literature review rather than an overview of our threat model." "The first paragraph discusses twelve edits, the
  first sentence of the second paragraph states that there are fourteen edits in total, and the rest of the second
  paragraph discusses the remaining two. What the fuck kind of organization is this?" "Occasionally using a colon (or a
  semicolon or a em-dash) to diversify the writing structure is fine. A healthy mixture of sentence structures and
  rhetoric makes the writing more pleasurable to read. Treating colons like some sort of silver bullet is quite
  frankly, autistic." "The third paragraph seems ok." "The main thing that needs to be fixed here before we can do
  anything else is the structure and organization." After a reordered draft: "a slight improvement from an
  organizational perspective, but it has a weirdly distant and passive tone ... start from square one: what does this
  subsection need to communicate, what information does it need to contain, and in what order should that information
  be presented? Once you have this confirmed, write the subsection like a human would." Approved the plan ("Let's go
  for it."); on the draft: "This is extremely disappointing. The writing is still extremely scattered, jumping from idea
  to idea without much regard for communicating a higher purpose." On the next (opening tied to §3's guarantees):
  "Okay, this is an improvement. The first paragraph connects the subsection to the framework directly, which is was a
  huge failure point of your previous attempts. The next most obvious issue with the subsection are the second and
  third paragraphs, which feel like an unhinged rant about what previous works have done ... cut it down to that. The
  fourth paragraph feels like it deserves more emphasis than it receives and is, again, held back by the fact that it
  surveys what other works have done rather than discuss what we are doing." After a humanistic review of the result:
  "I think we're struggling with this subsection because we cannot decide what its role is in the broader scope of the
  paper. For example, do details like the attacker's budget belong here or in section 5?" Then: start a new session on
  task planning and manuscript organization, with delicate pairs of subsections (e.g., 4.2 and one of §5) addressed
  together.
- **2026-11-24, the user's read of §4's lead and 4.1 (session 111).** Lead: the last sentence of the first paragraph
  "feels unnecessary, since the second paragraph discusses EMBER"; the import table and data directory sentences
  "slightly awkward. Let's rethink exactly what we need to discuss here and why"; "be a little weary about our use of
  the word 'table' because I think we use this to describe part of our framework." Claude then renamed standard PE
  terms; the user: "Please don't take my comments about the word 'table' so strongly. My point is that 'table' by
  itself can be ambiguous ... If we're referring to the section table, we should just call it the 'section table' ---
  using nonstandard names will make things more confusing, not less." 4.1: asked for "a more elegant name" (accepted
  *Extractor*); "At times, the writing can be a little choppy. Using colons as a replacement for natural language
  transitions ('for example', 'such as', etc.) is overused"; "The first sentence of the third paragraph is an excellent
  example of when a colon SHOULD be used!" (a colon introducing the rule that is changed: "We also change one rule of
  EMBER's parser: it starts the overlay where ..."); clarify that EMBER uses pefile, where the parsing rules come from.
  On approving: "the main idea is to diversify the rhetoric and language structure. That makes it interesting and fun
  to read." After Claude put in two "for instance": "you've taken my instruction far too extremely. Now there is an
  overabundance of 'for instance' transitions, sometimes inserted in awkward locations where they really don't need
  to be." After Claude removed both: "Why did you feel compelled to remove the first one?" (kept: "The byte histogram,
  for instance, counts ..."; removed: "EMBER, for instance, divides ...", where the example is the section sizes, not
  EMBER). Closing: "You overcorrected like crazy this session."
- **2026-11-19, §3 cut by trimming explanation (session 99).** First plan (22 items, −593 words) called "an
  excellent first-pass analysis"; asked for each cut to be assessed for (i) mathematical correctness and strength,
  (ii) the reader's comprehension and appreciation (doctorate-level security, privacy, ML researchers), (iii) flow, in
  that order, with improvements that keep most of each cut, listed least to most disruptive. Approved every revised
  item: "It's okay that we didn't quite hit 3250." Implied: a cut that drops a scope statement, a soundness caveat, or
  a back-referenced term is worth a few words to keep.
- **2026-11-19, body/appendix split of §3 (session 98).** Chose "Appendix C holds proofs only" (definitions and
  conditions of stated results in the body, commentary cut). On turning Table 7 into a stated lemma: "The table was
  meant to be illustrative and I feel like this takes the mathy-stuff too far" (cut it, kept in an `\iffalse` block).
  On the lemma behind Theorem 1: "I would rather keep the Lemma in the main body and leave its proof in the Appendix";
  then asked the same for the readout rule, and to fold a one-use helper lemma into the proof that used it. Kept the
  sentence bridging Gimenez et al. to direction tables once Claude gave its value; cut the recap sentence. Next round:
  "we'll let the math do more of the talking", trimming explanations and analysis rather than easy cuts.
- **2026-11-19, §3 cut (session 97).** Plan per subsection with exact replacement text; most items approved,
  two small cuts denied (the free-monoid sentence after equation (6), "They do not form a vector"). Analogies:
  "Shorten" for all three. Lemma 1: shorten in place, not move. Second round proposed moving a counterexample to the
  appendix: "We can't just cut sentences from the main section and place them in the appendix. That's confusing and
  creates more problems than it solves." On Appendix C: "I thought this would be all proofs, but it looks like there
  are some random other paragraphs"; "Why are there definitions in the appendix?" Decided to revisit the body/appendix
  split in a new session.
- **2026-11-19, §3 holistic review (session 96).** Approved most findings outright; asked to discuss the ones that
  change structure or claims before applying (closure claim vs §4, splitting one edit from sequences, the analogy
  paragraphs). "I approve all small/minor suggestions that improve clarity and consistency. Larger and more significant
  changes to the language should be run by me." Appendix B: "I envision this appendix being a stand-alone crash-course
  on the background material of section 3. It's okay if section 3 lightly repeats the definitions from this appendix."
  Analogy paragraphs (Gray et al., view maintenance, abstract interpretation): cutting all three is an option since §6
  may adjust, "shortening all three might be a better approach"; decide in the cutting session. On "not X but Y" and
  "thus" sentences: remove those that do not help, cautiously, not as a requirement.
- **2026-11-17, §6 cut (session 84), drafted without the paper-prose skill.** Šrndić and Laskov rewording, approved.
  *Constraints over features* at 321 words (plan ~300): approved; "it's okay that we weren't able to cut quite as
  aggressively". First split of *Robust and monotone detectors*: "the prose comes off as a little choppy and
  disconnected. Try to smooth it out without increasing the length too much"; the second version (sentences that lead
  into each other: "Realizable examples are costly to generate" before Lucas et al., the three Chen et al. papers
  together, "Rather than resist the edits it was trained on" as the opening) approved. *Certified defenses*: "whatever
  the edits mean" is "a little informal and unclear"; replaced by "by the size of its edits rather than by their
  kind", approved. *Incremental computation* at 118 words, approved. "We don't need to exactly hit our original
  target. We just need to make significant progress to it."
- **2026-11-08, §3.2 round 2 verdict.** "Quite satisfied." Hand edits only, for spacing and terseness: the lead
  shortened to "give $z'$ exactly (before the edit is applied) and thus the side effects of the transformation", "In
  other words" cut from Def 6, "the largest or smallest" instead of "the largest or, in a min pool, the smallest", and
  Prop 1's decompositions numbered. Implied: once the structure is right, the user trims wording by hand; prefer the
  shorter phrasing in leads and statements.
- **2026-11-07, §3.2 first read of the sprint-revised version (U1-U18 in `docs/archive/framework/sprint-framework-review.md`).** Def 6
  "quite good" (the user glossed $\uplus$ by hand). ¶1 "long and unfocussed", references other sections without
  reason, fails to introduce the subsection. The positions paragraph reads as "admitting to a significant limitation
  ... without any consolidation"; "an edit can have several deltas" obvious and its reason unconnected. The example
  from Algorithm 1 "largely fails": §3.1 needed one to picture the extractor, here "the math is somewhat
  self-explanatory"; the tokens caveat incomprehensible; no forward reference needed. Prop 1 abrupt; "In particular" a
  poor joint; (ii)'s "but not from the old value" unclear ("word salad?"). The explanation paragraph did three jobs;
  justify (i)-(iii) in order; the databases remark "really cool" but misplaced. The last two paragraphs "gobbledygook",
  "written without any real plan". Round 2 (2026-11-08) from a six-paragraph spine, plan approved; the {5, 3} example
  also dropped at the user's suggestion. Implied: lessons 32-33, lesson 20 limited.

- **2026-11-06, §2 review (written comments; plan approved, then implemented).** (1) Again: state Pierazzi et
  al.'s ideas as fact with a citation, not "Pierazzi et al. name/write ...", "Their account of ...". (2) Clarify what
  makes an attack feature- or problem-space (can a problem-space attack search in feature space?); answer: what it
  returns; keep it short. (3) The reachable set in its own paragraph, to mark it as our perspective (placed after side
  effects). (4) The side-effects paragraph ~20% too long ("good, but trim some fat"). (5) The motivation paragraph is
  the most important of §2: open with the unifying claim and **bold** each problem in the prose. (6) "Feels like we're
  missing something": the taxonomy is attacks/defenses x feature/problem space; naming needs our evaluation does not
  cover is fine, the closing makes the scope clear. (7) "Compute two descriptions" confusing; "the exact point one
  transformation reaches" sounds like plain extraction; the closing goes in its own paragraph, short and summative,
  saying the framework addresses the gap, with no terms §3 has not defined yet ("items"). Implied: a motivation
  section's key claim leads its paragraph; avoid vague nouns ("descriptions") for what we produce; never use a later
  section's terms in a summary.
- **2026-11-05, §3.2 second draft.** "Not making much progress"; asked Claude to reflect on its failures first.
  (1) The lead rambled and over-referenced other sections; it should say quickly what the subsection contains and its
  purpose in the framework; "parses" is needless domain specificity. (2) The paragraph after Def 6 still long-winded
  at the end; "what the hell is pi(1)" (an \eqref right after a symbol renders as an application). (3) A one-sentence
  definition ("contributes to") sitting alone looks strange: put it in the previous subsection if it is core, or
  inside the proposition, briefly. (4) "(5) applied to (7)" unintelligible: write "Definition 5 applied to ..."; the
  paragraph after Prop 1 was unreadable from notation and abbreviations. (5) No human interpretation of what the
  proposition gives, nor why the side effects are exact. (6) The last paragraph was LLM slop. Claude's reflection:
  it never read the rendered PDF, used equation numbers and section pointers in place of arguments, never said what
  the proposition means or why it is exact, and patched listed defects instead of rewriting. Implied: read the
  rendered text before showing; explain a result in words (what it says, why it holds, why exact) before or instead
  of a symbolic sketch; no \eqref as an argument.
- **2026-11-05, §3.2 first draft (item delta, Proposition 1, toy examples).** "Good", but "a little long-winded"
  and taking on "the long-winded hard-to-read characteristics of LLM writing". Specifics: (a) the paragraph after
  Definition 6 spelled out the patently obvious (a delta exists, the smallest one, others add the same items), while
  the one notable idea, that pi keeps contents and forgets positions, was "under-appreciated, under-emphasized, and
  under-discussed"; (b) Proposition 1 "extremely dense", complex notation, an index that seemed to mean two things
  (it did not, but the word "sum" did: our term and the summation sign in one formula); (c) "what is a pool?": defined
  only as two labels inside Definition 2's monoid list. Revised: the paragraph after Def 6 now develops why
  positions matter only through contents and through which items exist; Prop 1 restated from the kept items B with no
  summation signs or subscripts; "pools" defined in Def 2; ~1,100 -> ~880 words. Implied: spend a paragraph on the
  idea, not on facts any reader infers; prefer notation that names an object (B) over index-heavy formulas; a term
  used alone must be defined alone.
- **2026-11-05, §3.1 redraft (factorization, identity-free items, toy example in purple).** "A significant
  improvement." Preliminary notes before §3.2: number the equations; use parallel calligraphic spaces for the stages
  (Z -> V -> S -> X instead of a text label, M, and R^J), which also removes J from the first paragraph; tau for kinds
  "acceptable for now" (notation to improve later; change now only clear wins); no compound definition titles
  ("Contributions and the sum vector" -> "Contributions"); the "sum vector" is not a vector, so do not call it one.
  Implied: parallel objects get parallel notation; a name must be literally true; prefer simple definition titles.
- **2026-11-05, written review of the rewritten §2, §3 lead, §3.1, §3.2 (stopped at §3.3).** Verdict: §2 and §3.1
  are workable with revisions; §3.2 from Definition 6 to Lemma 1 is "unintelligible", "a completely unhinged rant";
  the user assumed §3.3-3.6 are no better and did not read them. Agreed: fix the second half's structure before any
  prose, and spend real effort on organization ("if we nail the organizational design, filling in the gaps becomes
  much simpler"). Word budgets are loose at this stage; the user simplifies by hand later.
  §2: tone "distant and passive" throughout. ¶1: add a sentence on how a feature-space attack's vector is turned into
  an object. ¶2: too much space on the problem-space constraints unless the framework uses them; more emphasis on the
  reachable set ("semi-novel idea of ours ... integral to our research"). ¶3: "A problem-space attack often starts
  from a feature-space target" confused the user (isn't that the feature-space attack?) and is not needed to reach
  side effects; too much credence to Pierazzi ("Pierazzi et al. write", "Their account of"): their paper is gospel,
  state its ideas as fact and cite; consolidation over-emphasized (just one source of side effects). ¶4: "really
  good"; make the three viewpoints stand out (on first read the user saw two); asked whether the three viewpoints map
  to our experiments; define "monotone".
  §3 general: too many symbols, and symbol types used inconsistently for similar constructs. Lead: "pretty good".
  §3.1 ¶1: fine but simplistic; consider tying it to a type theory; say that such features are extremely common and
  effective across domains; "an extractor doing stuff" is informal (though parts rely on it). ¶2 (elements): odd, no
  transition, too short; a definition? Def 1 (item): "wet clay", more vocabulary than needed; "identity" has no
  symbol; content could be written as $z$ restricted to the members. ¶3: identity "smells like a leaky abstraction",
  tied to pointers and executables, unbounded (identities of identities?); "same item iff same identity" seems
  wrong; the paragraph is informal and ungrounded. ¶4 (monoid lead-in): comes out of nowhere, delete. Def 2: write
  out both max and min pools; "much, much better" than Def 1, tight and intentional; "the identity element" was
  never introduced. ¶5: mention min pools; is this used later? ¶6 (terms): no idea what count/attribute/... mean or
  what contributions are for; consider separating the sum and contribution definitions (tightly coupled, discuss).
  Def 3 and Def 4: too thin, more detail. ¶7: readouts are not something we "need"; they are a class of mathematical
  object we identified, with commonly used feature functions as examples. ¶8: "residual" unexplained; the
  implementation remark is unwarranted. ¶9 (prevalence): good; cleaned-up tables may return here later.
  §3.2 ¶1: too abrupt an entry into the math; the written set is a convenience and should not be in the spotlight.
  Def 5 (item delta): "really good". ¶2: the forward reference is hand-wavy; must say that the standard way to get
  the delta is re-extraction, and why we would avoid it, which the section has not explained; "awful", "weird,
  LLM-passive voice", confusing. Def 6 (locating positions): the same thing as identity again; boring, overblown.
  ¶3-10: kinds appear abruptly after a definition about locating positions; incomprehensible; "honest tools" is "one
  of the stupidest sentences I have ever read" ("perhaps we should add a requirement about honest computers or honest
  physics"). Lemma 1: the claim is graspable, but not why it is true. ¶11: "LLM slop".
  Implied: (a) a definition that needs a paragraph of informal glossing to make sense ("identity", "locating
  positions decide whether an item exists") is not a definition; define by what the later results use, or drop it;
  (b) never stack concepts without examples or motivation, and introduce a concept before its subdivisions;
  (c) requirements must be about the mathematics, not anthropomorphic properties of software ("honest tools");
  (d) motivation comes before machinery: the reader must know why we want something (avoiding re-extraction)
  before the section works toward it; (e) state established ideas as fact with a citation instead of narrating
  what an author wrote; (f) active voice, a present author; (g) a whole subsection drafted without a reviewed spine
  failed: when the user cannot critique a spine, the spine is the problem.
- **2026-11-04, §3 spine (decisions D1-D5 and comments on P1-P10).** D1: Pierazzi's setup goes into a "Background and
  Motivation" section. D2: no domain examples in the framework while the theory is drafted ("keep the theory pure");
  keep the removed examples in LaTeX comments. D3: the term and readout tables are "simply disgusting"; out of the PDF,
  source backed up. D4: no figures yet; make the core framework beautiful first. D5: paper title "Bridging the Gap: A
  Closer Look at Adversarial Examples in the Problem Space"; section "Measuring Edits Across Feature Mappings" (or
  "... Changes in the Feature Space"); every section or subsection title fits on one line. General: the feedback is
  guidelines, not rules; follow Pierazzi's notation (calligraphic $\mathcal{Z}$, $\mathcal{X}$, bold vectors). P2:
  consider a symbol for the reachable set (a stylized R, or common notation) only if it improves the paper. P3: the
  consolidation account was overblown: side effects need not exist, consolidation is not always needed, and side
  effects arise without consolidation; it needs nuance. P4 is the most important paragraph of the preliminaries (the
  motivation and the shared gap). P5: plain language first or definitions first, either way balance the abstraction;
  connections to type theory welcome if not pretentious. P6: "an iteration of an extractor loop" is too informal;
  rather "a collection of elements analyzed jointly by the feature extractor". P8: separate the readout definition from
  the sum-then-readout definition. P9: weave the connections to formal theory through the subsection instead of
  appending them. P10: replace the domain table by a short paragraph on how common these extractors are, with examples
  across domains. On §3.3 (edits): P11 and P14 related, but P12 and P13 felt disconnected and unnecessary; the user
  could not critique the second half from the spine and asked for a whole-section draft instead. Implied: (a) a
  subsection needs a thesis it builds toward, like a definition or a result; (b) state cited mechanisms with their
  real scope (can, often, not always); (c) defer tables and figures until the prose is right.
- **2026-11-04, §3 (framework, drafted 2026-11-02 before the paper-prose procedure), written review of §3.1.**
  Verdict: "so awful that it's hard to provide good feedback"; the math is mostly correct, the presentation is not;
  rewrite the whole section from a new spine, keeping the content. Genre: a textbook style like Pierazzi et al. (S&P
  2020, TOPS 2025) is welcome; budgets are loose. Section and subsection titles ("Computing What Edits Do to
  Features", "The Problem") are boring and clumsy. §3 needs a short lead (the most important section of the paper).
  Typography looks wrong; add a symbol table to the appendix (done; the user will comment on notation against it).
  ¶1: "the objects an attacker edits" is a wrong definition of the problem space (attackers edit feature vectors too,
  in feature-space attacks); h introduced but not needed unless used later; Pierazzi's four constraints named without
  a gloss (gloss them briefly or drop them); the reachable set and "realizable evasion" undefined and unaesthetic.
  ¶2: "as is *usually* the case in malware detection" (hedge accurately); consolidation reads as a new idea worth its
  own paragraph yet is brushed off; the paragraph drifts into our experimental method ("no clue what the topic of this
  paragraph is"). ¶3: "opens the box" and the whole paragraph are LLM slop; EMBER features have no place in the
  framework's opening. Implied: (a) a framework paragraph has one topic, and methodology belongs elsewhere; (b) define
  borrowed concepts correctly and in the source's terms (Pierazzi's side-effect features are the features altered to
  satisfy the problem-space constraints, i.e., by consolidation); (c) every symbol must be used later; (d) no
  domain-specific instance in the general opening; (e) no figurative announcements of what the section does.
- **2026-11-04, §6 paragraphs 1-4, revised draft.** Accepted: "quite good", still sounds a little like AI in places,
  and the user will clean up and tweak parts by hand. It reached the bar: worth the user's handcrafted attention.
  The goal of drafting with Claude (user): rapidly prototype correct, coherent, fluid prose that the user then
  fine-tunes. Below that bar, fine-tuning takes longer than writing from scratch. Implied: correctness and coherence
  come first, and the remaining AI flavor is acceptable at this stage; the next unit can be larger.
- **2026-11-04, §6 paragraphs 1-4, first written review (all four).** ¶1: drop the extended version of Pierazzi et
  al. (a duplicate citation adds nothing); "the constraints have no closed form" was paraphrased without the reasoning
  that makes it support the claim (the user could not see how a closed form would help); restate our term
  "sum-then-readout"; the last two sentences can be shorter. ¶2: Simonetto et al. and Chernikova and Oprea were
  described accurately but with no visible reason for being there; the line of work was never described as a whole,
  so Dyrmishi et al. could not be placed in it; "The constraints themselves have to come from somewhere" switched
  subtopic without a signal; "require their users" (who is the user?); the closing contrast was long-winded and weak,
  and the good Sheatsley sentence was held back by the vague first half. ¶3: no transition into the paragraph; Incer
  and Gimenez squeezed into one sentence; Chen 2021 read as "a random paper that did this thing"; the key claim
  ("Each of these needs to know which features ... can move") is powerful but arrived without lead-up and without
  saying which works it covers (cite them); "Hidost" never introduced; too many of our own experimental results (an
  RW section is about ideas and claims); the closing statement of our contribution was "extremely weak", as if we
  did not respect our own paper ("The route from directions to robustness is theirs. We supply the directions").
  ¶4: drop "as Section 3 acknowledges"; the incremental-view-maintenance sentence had no role in the narrative; "are
  the ones our sums and pools obey" and "supplies the translation ... lifts single edits to a whole threat model"
  read as LLM-written; the database-versus-adversary contrast needed to be stronger. Implied: (a) say why each work
  matters to the paragraph's thread in the sentence that describes it; (b) describe a line of work's mechanism before
  its members; (c) introduce every named artifact; (d) related work positions ideas, not our numbers; (e) state our
  contribution with conviction and specifics; (f) don't paraphrase a cited reason you cannot explain; (g) abstract
  verb metaphors (supply, lift, translate, obey) are an LLM tell.
- **2026-11-03, §6 paragraphs 2-4 (constraints; detectors; incremental computation).** Drafted with the
  `paper-prose` skill in one pass, written into the `.tex`, **not yet read by the user** (flagged `% REVIEW`). The
  user is satisfied with the method (spine, one unit, self-review, log, skill update) and wants the skill to need
  less feedback over time.
- **2026-11-03, §6 paragraph 1, fourth draft.** Right content, but less clear than before: "falling back to
  LLM-rhetoric style". The tics: an announced count ("Learning by trial has two costs."), colon reveals, an emphatic
  "exactly this way", a cadenced triad ("applies ..., extracts ..., and sees what moved"), a metaphor ("inherits the
  same blind spots"), and mirrored "follow exactly ... follow soundly". Implied: when tightening an argument, Claude
  slides into rhetorical staging; state the point in plain sentences instead.
- **2026-11-03, §6 paragraph 1, third draft.** Good through the side-effect sentence and after the Pierazzi part.
  "Every component is left abstract ..." sounded naive and did not name the real limitation. Example attacks
  (Šrndić and Laskov, Demetrio et al.) need no lengthy description unless they made a further foundational
  contribution; spend the room on the limitation of such attacks and on what our work contributes. Implied: say the
  limitation concretely; examples get a citation, not a summary.
- **2026-11-03, §6 paragraph 1, expanded draft (rejected).** "Choppy, a series of statements rather than a paragraph
  with a purpose." Specifics: (a) harping on Pierazzi's black-box extractor was misplaced, since *everything* in their
  framework is abstract, which is what makes it a framework; (b) the jump from Pierazzi to Šrndić and Laskov was
  abrupt; (c) Šrndić and Laskov's bigger-picture contribution was unclear ("why this attack and not dozens of
  others?"); (d) semicolons used to chain list items. Implied: a paragraph has one purpose and its sentences build
  toward it; every cited work earns its place by its role in our story; the link to our work must be explicit;
  never position against a framework's abstraction as if it were a gap.
- **2026-11-03, the spec itself.** Rejected: hard bans and required techniques. Habits are rationed by frequency, not
  banned; techniques are used when they improve a passage; organization and layout are suggestions. Take risks; human
  writing has variance.
- **2026-11-03, §6 outline.** Accepted: four groups (problem-space attacks; constraints over features; robust and
  monotone detectors; incremental computation and provenance), closest work first. Cut: abstract interpretation (it
  belongs in the body where we use it). Run-in bold heads, no line break after the head.
- **2026-11-03, §6 sample paragraph (problem-space attacks).** Liked; wants more detail (up to +50%).
- **2026-11-03, length.** Sections may run 50-75% over budget while drafting (Section 5).
- **2026-11-04, §5 price-list paragraph.** "A fine start" but "a consistent mildly LLM-sounding style"; asked for a
  quick humanizing pass, then into the manuscript. Removed in the pass: the fronted causal opener ("Because the table is
  derived per operation, it also prices each one"), personified bookkeeping ("where the 3.9 points go", "Nearly all
  the price is in the constraints", "two operations account for most of it"), the summary hedge "beyond noise", and an
  advisory closer ("so a defender can weigh each operation's cost before deciding ..."). Put in instead: "we retrained
  ...", literal verbs ("removing it recovers 2.1 points"), and a factual last sentence.
- **2026-11-05, §3 as a whole (before reading §3.3-3.4).** Cut the toy example everywhere and every passage tying the
  framework to real feature sets (EMBER, Drebin, Hidost, CICFlowMeter; to be refactored into §4). No replacement
  plain-language examples ("not necessary", open to debate). Tables 1-2 "so unpleasant that it is hard to look at the
  PDF": redesigned (short math cells, no prose in cells, footnotes for conditions) and moved to the proofs appendix.
  And: "at times extremely hard to review your work because the writing is so unpleasant and challenging to get
  through"; good writing is a precondition for good feedback. Implied: the prose itself must be easy to read before
  the user reviews content; tables are never prose grids.
- **2026-11-06, §3.1 review (session 17).** Mostly questions, from confusion: what the contribution function maps to
  (because the sum space $\mathcal{S}$ was "the product" with no structure stated, and $\oplus$ was mentioned in
  passing); whether the big $\bigoplus$ is the small $\oplus$; what "agree on $K_j$" means; whether the three monoids are
  the only ones. On the Gray et al. paragraph: "a very simple idea that you made very difficult to understand" (why a
  total combines over parts and an average does not), and "how small must the support be" was rhetorical: the
  sentence "didn't make any sense", "gibberish". A proposed sentence on extending to other monoids was "choppy and
  robotic. Write this like a human would." Wanted: the loop language after Def 1 grounded by a short generic code
  listing ("tight and clean"), Remark 1 (granularity) gone as a tangent, the lead's §3.3 description as a bridge
  (items vs elements) and §3.4 in one sentence, "without extracting" corrected (readouts are re-evaluated). Approved
  phrasing pattern: ", a property that we exploit in Section X". Implied: a definition must state the structure of
  every object it introduces (what an element of $\mathcal{S}$ is, how $\oplus$ acts) before anything maps into it;
  an idea from a cited work gets its simplest concrete illustration, not a compressed paraphrase.
- **2026-11-06, §3.1 round 2 and verdict.** "This is fantastic", then six small points: appendices referenced in
  order (A, B, C); in Def 1 a symbol ($M$, $z[M]$) was introduced two sentences before its name, and "elements" was
  not emphasized; $\oplus$ needed one line saying what it is; the "as $\sum$ combines with $+$" analogy was unneeded;
  Def 4's colon and an equation stated with no comment on what it means; the readout paragraph should open with Gray
  et al.'s classes so the rest follows; "take a few forms" undersold the point (breadth: many features reduce to the
  shape). After the fixes: "§3.1 has improved enormously based on this round of feedback and editing." Implied:
  the question-first review procedure works; the remaining defects were introduce/name/gloss mechanics (lesson 31).
- **2026-11-08, Sound Directions (rounds 1-2 of the sprint).** Round 1 (from an 18-paragraph spine): "pretty bad",
  stopped before Def 9: abrupt lead with a defender's perspective; operation, $\theta$, "operation instance", and
  threat model unexplained or redundant; Incer et al. and monotone detectors unintroduced; "We ask ..." unnatural;
  "sort" a bizarre definition; the replacement paragraph and the footprint lead-in purposeless. Round 2: "We're having
  major problems. You keep writing entire paragraphs that don't mean anything and don't add anything. Its incredibly
  frustrating ... utterly meaningless rambling." On the round-2 lead: "too much LLM-speech"; drop "such as appending
  every possible content"; elaborate "deltas are not known in advance"; say what "sound" means; the last sentence
  "pure gobbledygook". On Def 7: not informative (what makes the transformations a group?); why both operation and
  threat model?; the last sentence repeats the preliminaries. Implied: every paragraph must pass a job test (the
  paragraph gate, `paper-prose`), definitions must be informative and non-redundant, the framework is neutral.

- **2026-11-09, Sound Directions round 3** (13 paragraphs from the gated plan, ~1,040 words): "still extremely
  problematic." The comments follow in a new session. Implied so far: the paragraph gate cut length and empty
  paragraphs but did not make the subsection readable; the cause is not yet known (prose, structure, or what the
  mathematics shows).
- **2026-11-09, Sound Directions round 3, the comments** (verbatim in `docs/archive/framework/sprint-framework-review.md`). Liked: the
  lead ("quite good", wants only two small clarifications), Def 7 ("an enormous improvement"), the paragraph on where
  signatures come from, the sums paragraph ("pretty well written"). Lost from the sign sets on: "what the fuck are $A$
  and $B$?" (undefined, clashing with Prop 1), "Don't know what you're talking about"; the derived table reusing $D$:
  "Are you even paying attention to what you're writing? I'm starting to worry that this entire framework is one
  massive AI hallucination." The rewrite and its restrictions: "Isn't a rewrite just a remove and an add together?",
  "way too confusing", "perhaps a leftover". The Omega sentence and the lead-in to Def 8: too brief, "a little more of
  an explanation", two or three sentences. The last paragraph: delete. Wants Table 7 (readout rules) in the body.
- **2026-11-09, Sound Directions round 4, the holistic read:** "Overall, this is very good. I only have one criticism
  ... at times, it feels like you try to do too much with a single sentence." About half a dozen uncomfortably long
  sentences (lead sentences 2 and 4, Def 7 sentence 1); "Definition 8, sentence 1 is a good example of a long sentence
  that isn't confusing. It has enough structure and transitioning language to cover several concepts nested under a
  single idea." Six sentences split (commit 528fdbb).
- **2026-11-09, §4 block 1** (opening, EMBER paragraph, §4.1 Items, Sums, and Readouts; ~720 words). Opening: "quite
  verbose", the four parts "more succinctly"; the checks: "misguided. The fact that we tested our code and it works
  doesn't deserve this much of a spotlight ... one or two sentences, maximum, mentioned in a sensible location (not in
  the section lead)." EMBER paragraph: "needs to be a little more detailed ... the first time that we're mentioning PE
  files or malware ... maybe 30% more"; "needs its own subsection. Otherwise, its just a hanging paragraph,
  documenting some of the most important information in the entire paper." §4.1: "quite good ... no complaints about
  its contents or writing style", but "concerned about the bulk and volume ... Most of this is engineering and
  book-keeping material ... Its boring and takes up nearly an entire column (about 5% of a manuscript)"; asks to
  reassess the emphasis per part and appendix helpers.
- **2026-11-10, §4 block 1 redraft** (lead, 4.1 EMBER and PE Files, 4.2 paragraph 1; appendix D). Lead's last sentence
  ("an instance from another domain supplies the same four") "a little confusing"; wants a separate sentence with a
  clearer message: a new instance also needs to supply these four aspects. 4.1: header description "can be less
  specific and a less detailed (~10-20% shorter)"; the point of the headers is to store critical metadata and describe
  the rest of the file (locations, sizes, executability); "The reader doesn't need to know that a particular structure
  called the DOS Header exists". EMBER paragraph "good. No complaints right now." 4.2: the first sentence "jumps too
  quickly into the sum-then-readout perspective of EMBER"; transition "gently and effectively" from the description of
  EMBER. "Just say, 'our tests confirm that the readouts' instead of 'on 2000 files, the readouts'." General: "sentence-
  structure in this block is a little repetitive. Consider reducing the number of ':'s."
- **2026-11-10, §4.1 merged.** Asked to merge the PE paragraph and the EMBER paragraph (~50-100 words shorter):
  "A lot of the ideas between the two of these are shared: EMBER essentially represents the salient metadata and
  statistical properties of PE file structures." The merged draft interleaved them sentence by sentence (a PE part,
  then EMBER's features from it): "some aspects of it are poorly designed. You're bouncing back and forth between
  discussing the EMBER feature and the PE format which is extremely confusing." Hand edits to the first two sentences
  ("The instance we consider is ...", "(we use the most recent version, EMBER-v3~\cite{joyce2025ember})"). Rewritten
  as the format first, then EMBER's features over those structures.
- **2026-11-10, §5 block 1** (lead, 5.1, 5.2 realigned with §3-4). "I didn't review this carefully, but it looks
  reasonable. I have a pretty big concern about the structure and organization of this section ... out of scope for
  the current section ... finish writing up this section, to bring it up to date with the rest of the manuscript. We can
  address my structural concerns after that ... I suspect we're going to have to rewrite this anyway." Implied: for
  now, realign §5's vocabulary and claims quickly; the structural rewrite comes after.
- **2026-11-10 (session 31), §5 rewrite blocks 1-2** (lead, 5.1, 5.2 "What Hand Analysis Misses"). Lead "pretty good";
  asked for refs to 5.1 and 5.4. Setup: "Don't state that the experiment is at 'pilot scale'. Just state the numbers";
  cut "Every attacked file is written to disk..." ("it basically suggests that our code is correct ... its assumed that
  we tested our code thoroughly"); attacks paragraph overlaps §4.3 ("especially awkward if or when we incorporate another
  domain"); "weird, to state that the toolkit attacks come from Gimenez. Shouldn't we cite the original authors";
  "I don't know what 'a population of 10 for 10 iterations' means"; the seen/held-out split needs cross-validation
  ("Otherwise, its going to look like we're manipulating the experimental setup to our favor"); "The description of
  the adaptive attack is very dramatic. Just state what it is and cut all this decorative fluff out"; the last
  sentence (5,000 vs 100) "doesn't make sense. If its important, make it clearer"; par 3 is where to say files are
  re-extracted and briefly why; "a little too much information. Simplify and streamline"; "73063 edits" never
  explained. 5.2 par 1: "I'm completely lost by this first paragraph" (setup didn't prepare it, or it doesn't
  introduce the subsection, or both). Rest of 5.2: "written pretty well at the sentence-by-sentence level" but "lack
  of clear internal narrative and internal structure ... interleaves implemenation/experimentation details, results,
  and analyses ... challenging to skim"; suggested subsubsections or boldface demarcation.
- **2026-11-11 (session 35), second review of the §5 lead and 5.1 Setup** (revised version, 0069f56). Lead: "Can we
  clarify what we mean by 'and that each falls short'? I'm not sure if we actually made that claim before, so verify
  that. I think we could describe the limitation of the three ways people find the reachable set with a tad more
  nuance." Setup: "add a small transition at the beginning of the first paragraph"; "Why are we using a 10% sample of
  EMBER-2024? If this is just for the pilot study, ... one of the first things we need to do once we finish this
  write-up is scale this up"; the last sentence of paragraph 1 (threat model, byte budget) "might belong better in the
  second paragraph, since its about the attacks"; "What you mean by 'A defense that is learned from attacks' is
  unclear. Is this talking about adversarial training? If so, its completely vague. Also, use active voice"; "The
  adaptive attack has not been introduced yet, so the phrasing is not appropriate. Also, what exactly makes this
  attack adaptive? The fact that it combines different types of perturbations?"; "If the query budget matters little,
  why are we emphasizing it? All told, this paragraph is a confusing, unstructured mess"; label the paragraphs with
  run-in headings as in the next subsection; "The last paragraph has too much jargon."
- **2026-11-11 (session 35), the revised 5.1 (e3375ca), stopped in paragraph 2.** "You write that 'Unless stated
  otherwise, the attacks may use every operation of the full threat model...', but at the same time, we're using
  toolkit attacks that only apply a single perturbation, I thought? How does this make sense?" On the budgets: "Dude,
  holy shit, just fucking state the number of queries you're using. Why does it take you multiple sentences to
  communicate this astronomically simple fact? I had to read this like three times." "'it is designed against the
  detector it attacks' is completely and utterly inadequate to describe what you mean by 'adaptive'. Every attack in
  the paper is designed (to some extent or other) against the detector it attacks." The description of the adaptive
  attack: "completely and utterly autistic." "This is terrible and I didn't even finish the second paragraph."
- **2026-11-11 (session 36), the note before drafting §5.4 (seven open points, not prose).** On the sums row's
  adaptive cell (no run backs the footnote as written): "This is a pretty stupid issue to be concerned about." On
  making Table 4 one protocol by rerunning the adaptive cells on the 10% models: "We're obviously going to scale other
  parts of the paper up. Scaling this part down is braindead." On replacing the any-of-eight toolkit column with
  single-attack columns (memory `report-attacks-separately`): "This rule obviously wasn't meant to be everywhere.
  Again, this is pretty braindead." The rest (no 51%-vs-toolkit comparison, no 915/1,070 tightness number, cost
  paragraph dropped, title) "Sure." Then, after a plain explanation of 5.4: "Are we able to provide a meaningful
  result that security practioners will care about." Claude's answer (the expert-set comparison is the practitioner's
  result; 1% FPR is lenient, 0.1% shows ~10 points) was accepted ("Yes"). Blocks 1-2 of 5.4 drafted (8fd8c9c); no
  feedback on the prose yet: "I am too tired to provide feedback. Our work over the past two days has been exausting
  and quite disappointing."
- **2026-11-11 (session 37), §5.4 (8fd8c9c) reviewed by Claude with the humanistic-paper-review skill, at the
  user's request instead of their own review.** The review's headline: three paragraphs relied on something explained
  later (the population in *The price*, the additions threat model and its 92.2% in *Against hand-picked features*,
  the sums' advantage before *Where the cost lies*). The user: "I think I agree with the headline points, but less so
  with the small issues you've pointed out, e.g., the 'recurring patterns' and 'term ledger issues'." Asked why
  restructuring could work; after the explanation (order the paragraphs by the questions a reader asks in turn, so
  nothing points forward): "Yeah, I think we can apply the structural shift, then." Applied: price, where the
  guarantee holds, where the cost lies, width, hand-picked, beyond the guarantee.
- **2026-11-11 (session 38), §4 reviewed by Claude with the humanistic-paper-review skill (eight findings).** The
  user: "One of your goals seems to be to cut content and trim. This is good, but I think some of your suggestions are
  taking things to far. Moving very small snippets to the appendix, for example, is going to do more harm than good."
  On the Zainab et al. sentence: "It feels like we're stating this finding from the MAB-Malware paper but we aren't
  nessecarily applying it in our work. I'm not 100% whether we even need this sentence or what its value is." (Deleted
  after Claude found MAB-Malware uses code randomization, which the threat model excludes.) On signature vs.
  certificate: "Are the PE signature and PE certificate interchagable terms?" On the signature paragraphs of 4.3: "I
  don't 100% follow your suggestion." On 4.4: "I have no idea what this paragraph is tring to communicate." On the
  lead: replace the list "items, contributions, and readouts" with the sum-then-readout noun, "Then the fact that its
  a list four is clear." The two awkward sentences: "Both of those sentences you picked out are pretty ugly." On
  process: Claude renumbered the findings in its reply and proposed too large a first pass: "You've applied a new
  numbering system, which makes things extremely confusing. You're proposed first pass is also too ambitious. The
  point of breaking this up it to move some of the findings outside of my frontal cortex to allow me to focus on the
  remaining ones." First pass: findings 1-3 and 6-8; 4 and 5 later.
- **2026-11-12 (session 40), Claude's lightweight second review of §4 (three findings: 4.3.2's sample-based part
  vague, an interrupting sentence in 4.3.2 ¶3, closure stated flat in 4.4).** The user: "Nice analysis. #2 and #3 seem
  especially straightforward to fix. #1 might require a bit more care and reasoning, so think deeply about how you
  might improve this writing weakness and don't make mistakes. Go ahead and address the issues in the paper."
- **2026-11-12 (session 41), humanistic review of the §5 lead and 5.1, pass 1** (Claude's review, seven findings).
  Approved 1 ("the computation" named), 3 (the cost finding tied to the directions, "measurable" gone), 4-7 (declined
  edits sentence, the 100-vs-2,000 check with its reason, the parameter list trimmed, which detectors are monotone).
  On 2 (adaptive attack named in the lead before 5.1 defines it): "I think its okay to mention an 'adaptive attack' in
  passing in the section's lead. The lead doesn't need to formally define every concept. It just needs to give the
  reader a rough idea of what the section is about and what its purpose is ... I don't want to get into the details
  about the attack. For example, we could state something like '... in both cases a stronger, white-box adaptive
  attack confirms ...' which helps clarify the nature and role of the attack."
- **2026-11-12 (session 41), humanistic review of 5.2, pass 2** (seven findings). On 1 (the lead asks a question it
  never answers): "I want to make some serious structural modifications to this section with regard to how the
  research questions are presented, i.e., 'asked', and how the findings are presented, i.e., 'answered'. For now, we
  can make the suggested change (answering the question) just to keep the draft smooth, but note that at a later
  point, I want to apply structural enhancements to provide more visual emphasize to the questions and answers."
  Approved 2-6 and the two drift items (adaptive search -> attack; plain layouts -> population). On 7 (Rich header
  undefined): "I'm actually less concerned about this ... its a specific PE construct and the reader can look it up.
  We could clarify that its the 'PE file's rich header' or something if absolutely nessecary." On the review process:
  the user does not read the section end to end during the review, but approves or rejects each proposed change.
- **2026-11-12 (session 41), humanistic review of 5.3, pass 3** (five findings plus the "unconstrained detector"
  clause in 5.1). "I agree with your recommendation." All applied, including #2's rewording of what the derived table
  shows about the 142 features the attacks did not lower ("marks them as features an edit may lower", not "tells them
  apart").
- **2026-11-12 (session 41), humanistic review of 5.4, pass 4** (six findings). "I agree with your recommendation."
  All applied, including #2: the 0.1% per-operation costs ("about four") cut as within retraining noise, the noise
  caveat first.
- **2026-11-12 (session 42), Claude's holistic review of §5** (seven findings, weighted toward how much a reader will
  care about the contributions). 1 (no prior claims stated, so the findings read as truisms confirmed): "Agreed and
  approved. Let's do this carefully and thoughtfully to keep things tight and avoid too overlap with other sections
  like the background and related work." 2 (the lead gives mechanisms, not consequences): "Agreed and approved, albeit
  to a lesser extent. Out discussion and analysis of this should be brief." 3 (5.4 names one alternative) and 4 (5.2's
  cost paragraph concedes rather than states its stake): "Approved." 5 (5.3's topic sentences describe the defenses,
  outcomes later): "I don't know, I'm worried that this is trying too hard to curtail to a very lazy reader. We need
  to balance the needs of a fast reader and a deep reader. I'm open-minded, but right now, I'm not convinced." 6 (no
  table shows 5.3): "Sure, we can consider this when rebuilding the tables. But its needs more thought." 7 (§2
  promises an attack and a defense): "This is true. We have a weakness here that we can't immedietly fix. Make a note
  of it and we'll keep it in mind for the rest of the project."
  On Claude's reassessment of 5 (drop it: after finding 1, PV's paragraph runs from their claim to our replication to
  the rename; the fast reader has the leads): accepted implicitly ("I agree with that loose end. Please make that fix",
  on the uncited "usually tested against an attack it did not learn from").
- **2026-11-12 (session 42), the table remake, first attempt (mock-ups in
  `docs/archive/table-mockups-2026-11-12/`).** The user's brief before the mock-ups: "My general preference for tables
  is that they should err on the side of being 'data-dense' as opposed to 'linguistically-dense', although there are
  absolutely times when exceptions to this rule result in superior outcomes. We should design the table in a way that
  (i) effectively communicates out findings, (ii) is aesthetically pleasing, and (iii) is extensible if we later choose
  to add additional domains. Planning for extensibility is the most challenging of these, but also the most flexible;
  all told, it should be the least important consideration when designing the tables." On the mock-ups (option 1: the
  hand table's errors with Cause and Files columns; a new 5.3 table of the learned defenses with a "weight on
  lowerable" column; Table 4 in one column; a per-operation cost table; option 2: one detectors table grouped by where
  the directions come from): "Okay, these are pretty bad, quite possibly as bad if not worse than what we already had."
  No specifics given; the session ended there.
- **2026-11-12 (session 43), the table remake, restarted: what the user dislikes.** Asked with multiple-choice options
  (Claude's hypotheses). Table 4 and its one-column mock-up: all four picked (the footnote symbols, the long caption that
  argues the finding, phrase row labels, two threat models and two training sets in one table with empty cells).
  Table 3: "Prose cells", "Looks/typography", and "I don't know, maybe this shouldn't be a table? Would an enumerate of
  other structure look better and communicate the same information?" Good models: "My ExeFormer tables", "Lucas et al.
  Table 2", and "Almost any table in a published paper looks better than these. Seriously, these are the ugliest tables
  I have ever seen in my life. I'm open minded to figures, but if we can't figure out how to make a good looking table I
  don't think we'd be able to make a good looking figure." First to remake: Table 4.
  Shown the current Table 4 next to version A (two one-column tables: short row labels, arrows, bold best, one-line
  captions, evasion as counts, inside/outside the threat model for additions, adaptive results moved to the text):
  "Okay, this is not perfect, but its good enough that I can actually look at it, read it, understand it, all while
  not wanting to throw up. To improve these two tables, the main thing we probably want to do is improve the
  consistency between them, which might be out of scope right now, as it could involve running extra experiments.
  Anyway, its a decent improvement. Last thing: can we put the two tabular environments in the same table environment,
  to keep them together?"
  Table 3, shown as the current table (page 1), a slim one-column numeric table grouped by population (page 2), and a
  numbered list by cause replacing the table and "Why it errs" (page 3), with Claude recommending page 3: "Page 2 is a
  clear winner." Then, before it went in: "I'm undecided between page 2 and page 3. Think deeply about which option is
  more effective for our research as a whole. Then make your decision accordingly." Claude chose page 2 (the finding at
  a glance; PE parser details stay in a float and one sentence; the table's columns carry over to other extractors and
  domains; consistent with the new Table 4).
- **2026-11-12 (session 44), the check-in on more tables.** Claude laid out what each §5 subsection shows (5.2 and 5.4
  have tables, 5.3 none) and recommended one table, for 5.3. The user: "So we have a table for 5.2 and 5.4 but not 5.3?
  If that is the case, then I think a table for 5.3 is warranted, but only if the table can represent that section's
  question and that section's answer. What do you think?" Claude proposed a shape and named two snags (ERDALT falls to an
  attack it learned from; the "flagged beforehand" column measures different things per row) and asked which way to
  go. The user: "I would like for you to analyze the decision yourself and provide a recommendation."
- **2026-11-13 (session 53b, parallel to R7), R17: Theorem 1's monoids and the ratio's side condition.** Claude
  proposed four fixes from Reviewer A (W1, W3). On the universality/locality "gap" (any mapping fits with one
  whole-input item): "I mostly disagree ... The definition of an item is hierarchical: an object composed of items is
  also an item itself. If anything, this is a strength of the framework, not a limitation, because its still
  well-defined at its limits. ... the proposed fix presents a solution to a problem that doesn't really exist. Its not
  surprising that you would think this way: you've been trained to find vulnerabilities and exploits, minute cracks
  that no real human would notice or care about." (Open to a deeper exploration of how size and locality matter.)
  On "ordered monoids whose operation is nondecreasing in each argument": "very challenging to understand, which makes
  it difficult to appreciate, and impossible to apply." On adding a clause for the ratio's zero case: "Baking
  additional clauses into the framework to handle minute details like this can often be harmful." On the misleading
  minima sentence in Appendix D: "overstated. No human reviewer is going to identify this." Claude's second proposal
  (send other monoids and non-conforming ratios to the existing "both" fallback): "rather than fix the problems,
  you're proposing to essentially ignore them ... its also lazy and limits the strength of the framework. When I
  encouraged you to keep the solutions small and simple, I assumed you wouldn't propose bad solutions that are small
  and simple." Accepted: the weaker ratio condition (a = 0 whenever b = 0), which covers more ratios; the named
  property with the −3 example, after asking "does this type of monoid have a standard name ...? If we're referring to
  an established type of algebraic structure, that could help us simplify our explanation" and "Rather than deeply
  explain things ourselves we can provide a lighter explanation and refer the reader to the Fuchs paper."

**2026-11-17, §6 *Problem-space attacks*, cut from 160 to ~85 words** (Pierazzi et al.'s condition and their
formalization removed as repeats of §2; Šrndić and Laskov dropped; "Problem-space attacks, as formalized by Pierazzi et
al., search over transformations ... The toolkits ... work this way ... We compute the side effects from the extractor
itself ..."): "This is one of the worst things I have ever seen you write. I do not approve it." Reverted.
  The user, next turn: "The original paragraph wasn't that long to begin with, it read smoothly, and it emphasized the
  correct ideas at an appropriate level." (The cut version read as abrupt and jarring, in cruder words.) Kept as is.

**2026-11-23 (session 107), §4 review and cut.** Fresh humanistic review of §4 (eight findings plus minor points and
Appendix D's pairing). The user: "Okay, keep in mind that section 5 is quite out of date and we'll update it in the
next session. We shouldn't make changes to section 4 based on things from 5 that are out of date. Otherwise, I approve
for you to make all suggested changes, in one pass, based on your best judgement." (So the *shifts* model, unused by
the current §5, was kept.) The cut, 19 items from 1,956 to 1,695 words, ordered least to most disruptive with ⚑ on
five: "I approve them all." Then, while Claude was writing the docs: "Actually, I approve all except the ⚑ items.
Sorry." The five ⚑ items (the lead's feature list, header growth's "when", the Definition 5 tie for dropped
features, the population shares' restated definition, the parser-read positions paragraph) restored; 1,792 words.

**2026-11-23 (session 108), §5 rebuilt.** Asked what "out of date" covers (four options), the user chose all four
(setup to the scale-up, new competitors, the refactor moving the detectors into §5, terms from §4); on the stray
fragment: "I don't care." Asked where Corollary 1 goes in §5: "I think we need to reassess the first part of the
section's narrative. Where to put the proposition depends on how we do this." Shown two narratives (A: the corollary
as the yardstick every source of knowledge is judged by; B: minimal change): "We'll take your recommended approach."
After the new lead: "I'm a little concerned about the transition into this part of the reseach entirely. The section
is called "Evaluation" but I'm almost worried that its not clear what we're evaluating. Do you think the reader is
well-prepared to understand the flow of the research paper hollistically?" Claude proposed fixing §2's closing
sentence now and offered titles (*What Each Source of Knowledge Misses*, *Where Knowledge of Edits Comes From*): "§2's
closing sentence is precicely the type of thing modification we'd handle when doing an end-to-end pass for
consistency and narrative. I'm interested in changes we'd want to make locally to this section itself. I agree that
maybe changing the title could be helpful but the options you listed seem to indicate that you don't even understand
the section itself." Asked for a ground-up planning phase like §4's. Shown seven design questions: "Its almost
impossible for me to answer any of these questions. We're still very early on in the construction of this section and
I'm largely unfamilliar with what its going to eventually contain. I encourage you to think carefully about each of
the points, weigh the options and their strengths and weaknesses, and make the best decision accordingly." And: "there
is a strong likelihood that we will eventually need to benchmark additional adversarial defenses ... We should
consider how well the section can be extended to incorporate additional defenses when designing and writing it." On
the *shifts* detector: "If we already have this implemented, tested, and we're currently running experiments with it,
then yes ... If not, then we'll push the decision ... down the road; although, I agree, its seems useful." Then:
"Okay, please draft the rest as well."

**2026-11-24 (session 109), §5 and Appendix E reviewed and cut.** Humanistic review (ten findings: the lead names only
one failure mode; "cautious" means opposite things for Gimenez et al. and Severi et al.; the lead's definition and
corollary between the question and the findings; the derived table's predicting role unstated; three sources but two
subsections; Table 4's caption without a takeaway; adversarial training's numbers against the table; 5.3's heads and
order; 5.4's price stated twice; Appendix E seams). The user: "Please fix all issues." Applied in one pass. Asked
whether to cut now and to what target: "Okay, let's run it as a general purpose cleanup to tighten the writing. We can
probably shoot for ~4000 words if we need to establish a number but it doesn't really matter that much. Proceed."
Shown 18 unflagged items and two ⚑ (leave-one-out shortened; trial's closing turn): "Okay, implement the non-⚑ cuts."
(4,639 to 4,406 words.)
