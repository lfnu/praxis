import Testing
@testable import PraxisApp

@Test func coachingPreservesTheLearnersQuestion() {
    let draft = LearningDraft.select("Predict", in: "How does amplitude affect period?")
    #expect(draft == "/learn predict How does amplitude affect period?")
    #expect(LearningDraft.select("Check", in: draft) == "/learn check How does amplitude affect period?")
    #expect(LearningDraft.select("Hint", in: "") == "/learn hint ")
}

@Test func studioCoachingKeepsOnePrefix() {
    var draft = "Which measurement would change my design?"
    for step in ["Discover", "Research", "Create", "Question", "Transfer"] {
        draft = LearningDraft.select(step, in: draft)
        #expect(draft == "/learn " + step.lowercased() + " Which measurement would change my design?")
    }
}
