import Testing
@testable import PraxisApp

@Test func coachingPreservesTheLearnersQuestion() {
    let draft = LearningDraft.select("Predict", in: "How does amplitude affect period?")
    #expect(draft == "/learn predict How does amplitude affect period?")
    #expect(LearningDraft.select("Check", in: draft) == "/learn check How does amplitude affect period?")
    #expect(LearningDraft.select("Hint", in: "") == "/learn hint ")
}
