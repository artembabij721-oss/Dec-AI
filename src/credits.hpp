#pragma once

// Amounts are stored in half credits to avoid rounding errors.
struct CreditState {
    long long halfCredits;
    long long day;
};

inline constexpr long long CHAT_COST = 50;

inline constexpr void updateDailyCredits(CreditState& state, long long today) {
    if (today > state.day) {
        state.halfCredits += today - state.day;
        state.day = today;
    }
}

inline constexpr bool spendChatCredits(CreditState& state) {
    if (state.halfCredits < CHAT_COST) return false;
    state.halfCredits -= CHAT_COST;
    return true;
}

static_assert([] {
    CreditState state{100, 10};
    updateDailyCredits(state, 10);
    if (state.halfCredits != 100 || !spendChatCredits(state)) return false;
    updateDailyCredits(state, 13);
    updateDailyCredits(state, 11);
    if (state.halfCredits != 53 || state.day != 13) return false;
    if (!spendChatCredits(state) || spendChatCredits(state)) return false;
    return state.halfCredits == 3;
}(), "Credits must be granted once per day and charged in half-credit units.");
