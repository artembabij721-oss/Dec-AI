// Included inside the implementation namespace in main.cpp.

int savedStyle() {
    int index = geode::Mod::get()->getSavedValue<int>("style", 0);
    return index >= 0 && index < DEC_AI_STYLE_COUNT ? index : 0;
}

bool validHex(std::string const& value) {
    if (value.empty()) return true;
    size_t start = value[0] == '#' ? 1 : 0;
    if (value.size() != start + 6) return false;
    return value.find_first_not_of("0123456789abcdefABCDEF", start) == std::string::npos;
}

CCMenuItemSpriteExtra* uiButton(CCMenu* menu, std::string const& title, CCObject* target,
                                cocos2d::SEL_MenuHandler callback, CCPoint position, float maxWidth) {
    auto sprite = ButtonSprite::create(title.c_str());
    auto item = CCMenuItemSpriteExtra::create(sprite, target, callback);
    float width = sprite->getContentSize().width;
    item->setScale(std::min(0.72f, maxWidth / std::max(width, 1.f)));
    item->setPosition(position);
    menu->addChild(item);
    return item;
}

CCLabelBMFont* uiLabel(CCNode* parent, std::string const& text, CCPoint position, float scale) {
    auto label = CCLabelBMFont::create(text.c_str(), "chatFont.fnt");
    label->setScale(scale);
    label->setPosition(position);
    parent->addChild(label);
    return label;
}

CCMenu* uiMenu(CCNode* parent) {
    auto menu = CCMenu::create();
    menu->setPosition({0.f, 0.f});
    parent->addChild(menu, 5);
    return menu;
}

class StylePopup : public Popup {
    CCNode* pageNode = nullptr;
    CCLabelBMFont* selectedLabel = nullptr;
    int page = 0;
    static constexpr int perPage = 14;
    void redraw() {
        pageNode->removeAllChildrenWithCleanup(true);
        auto menu = uiMenu(pageNode);
        for (int i = 0; i < perPage; ++i) {
            int index = page * perPage + i;
            if (index >= DEC_AI_STYLE_COUNT) break;
            std::string name = DEC_AI_STYLES[index];
            if (index == savedStyle()) name = "* " + name;
            auto item = uiButton(menu, name, this, menu_selector(StylePopup::onStyle),
                                 {115.f + (i % 2) * 210.f, 249.f - (i / 2) * 29.f}, 190.f);
            item->setTag(index);
        }
        uiButton(menu, "<", this, menu_selector(StylePopup::onPrev), {80, 29}, 48);
        uiButton(menu, ">", this, menu_selector(StylePopup::onNext), {340, 29}, 48);
        uiLabel(pageNode, std::to_string(page + 1) + " / " +
                std::to_string((DEC_AI_STYLE_COUNT + perPage - 1) / perPage), {210, 29}, .65f);
    }
    bool setup() {
        if (!Popup::init(440, 300)) return false;
        setTitle("Decoration Styles");
        page = savedStyle() / perPage;
        pageNode = CCNode::create();
        m_mainLayer->addChild(pageNode);
        redraw();
        return true;
    }
    void onStyle(CCObject* sender) {
        int index = static_cast<CCNode*>(sender)->getTag();
        if (index >= 0 && index < DEC_AI_STYLE_COUNT) {
            geode::Mod::get()->setSavedValue<int>("style", index);
            if (selectedLabel) {
                selectedLabel->setString(DEC_AI_STYLES[index]);
                selectedLabel->setScale(selectedLabel->getContentSize().width * .62f > 115 ? .47f : .62f);
            }
        }
        onClose(nullptr);
    }
    void refreshPage(float) { redraw(); }
    void onPrev(CCObject*) {
        if (page > 0) {
            --page;
            this->scheduleOnce(schedule_selector(StylePopup::refreshPage), 0.f);
        }
    }
    void onNext(CCObject*) {
        if ((page + 1) * perPage < DEC_AI_STYLE_COUNT) {
            ++page;
            this->scheduleOnce(schedule_selector(StylePopup::refreshPage), 0.f);
        }
    }
public:
    ~StylePopup() override { if (selectedLabel) selectedLabel->release(); }
    static StylePopup* create(CCLabelBMFont* label) {
        auto p = new StylePopup();
        if (p->setup()) {
            p->selectedLabel = label;
            if (label) label->retain();
            p->autorelease();
            return p;
        }
        delete p;
        return nullptr;
    }
};

class SettingsPopup : public Popup {
    geode::TextInput* colorInput = nullptr;
    geode::Toggler* background = nullptr;
    bool setup() {
        if (!Popup::init(420, 255)) return false;
        setTitle("Dec AI Settings");
        uiLabel(m_mainLayer, "Change level background", {155, 192}, .75f);
        background = geode::Toggler::createWithStandardSprites(.75f);
        background->setPosition({325, 192});
        if (geode::Mod::get()->getSavedValue<bool>("background", false)) background->toggle();
        m_mainLayer->addChild(background, 5);
        uiLabel(m_mainLayer, "Custom color (hex, optional)", {210, 151}, .72f);
        colorInput = geode::TextInput::create(190, "#42BFFF", "chatFont.fnt");
        colorInput->setCommonFilter(geode::CommonFilter::None);
        colorInput->setMaxCharCount(7);
        colorInput->setString(geode::Mod::get()->getSavedValue<std::string>("custom-color", ""));
        colorInput->setPosition({210, 120});
        m_mainLayer->addChild(colorInput);
        uiLabel(m_mainLayer, "Leave empty for automatic colors", {210, 88}, .58f);
        auto menu = uiMenu(m_mainLayer);
        uiButton(menu, "Save", this, menu_selector(SettingsPopup::onSave), {210, 43}, 110);
        return true;
    }
    void onSave(CCObject*) {
        auto color = colorInput->getString();
        if (!validHex(color)) { alert("Enter a 6-digit hex color, or leave it empty."); return; }
        geode::Mod::get()->setSavedValue<bool>("background", background->isToggled());
        geode::Mod::get()->setSavedValue<std::string>("custom-color", color);
        onClose(nullptr);
    }
public:
    static SettingsPopup* create() {
        auto p = new SettingsPopup();
        if (p->setup()) { p->autorelease(); return p; }
        delete p;
        return nullptr;
    }
};

struct ChatEntry { bool user; std::string text; };
std::vector<ChatEntry> chatHistory;
bool historyLoaded = false;

void loadHistory() {
    if (historyLoaded) return;
    historyLoaded = true;
    std::istringstream in(geode::Mod::get()->getSavedValue<std::string>("chat-history", ""));
    int user;
    std::string text;
    while (in >> user >> std::quoted(text)) chatHistory.push_back({user != 0, text});
    if (chatHistory.size() > 40) chatHistory.erase(chatHistory.begin(), chatHistory.end() - 40);
}

void addHistory(bool user, std::string text) {
    loadHistory();
    chatHistory.push_back({user, std::move(text)});
    if (chatHistory.size() > 40) chatHistory.erase(chatHistory.begin());
    std::ostringstream out;
    for (auto const& item : chatHistory) out << item.user << " " << std::quoted(item.text) << "\n";
    geode::Mod::get()->setSavedValue<std::string>("chat-history", out.str());
}

struct PendingMessage {
    std::string text, style, color;
    bool background;
};

std::vector<std::string> wrapChatLines(std::string const& text) {
    std::vector<std::string> lines;
    std::string line;
    size_t glyphs = 0;
    auto glyphCount = [](std::string const& s) {
        size_t count = 0;
        for (unsigned char c : s) if ((c & 0xC0) != 0x80) ++count;
        return count;
    };
    for (size_t i = 0; i < text.size();) {
        unsigned char c = static_cast<unsigned char>(text[i]);
        size_t bytes = c < 0x80 ? 1 : c < 0xE0 ? 2 : c < 0xF0 ? 3 : 4;
        bytes = std::min(bytes, text.size() - i);
        if (c == '\r') { ++i; continue; }
        if (c == '\n') {
            lines.push_back(line);
            line.clear();
            glyphs = 0;
            ++i;
            continue;
        }
        line.append(text, i, bytes);
        i += bytes;
        ++glyphs;
        if (glyphs >= 44) {
            auto space = line.find_last_of(' ');
            if (space != std::string::npos && space > 0) {
                lines.push_back(line.substr(0, space));
                line = line.substr(space + 1);
                glyphs = glyphCount(line);
            } else {
                lines.push_back(line);
                line.clear();
                glyphs = 0;
            }
        }
    }
    if (!line.empty() || lines.empty()) lines.push_back(line);
    return lines;
}

class ChatPopup : public Popup {
    geode::ScrollLayer* scroll = nullptr;
    geode::TextInput* input = nullptr;
    CCLabelBMFont* styleLabel = nullptr;
    std::deque<PendingMessage> pending;
    bool closed = false;

    void redraw() {
        if (!scroll) return;
        auto content = scroll->m_contentLayer;
        content->removeAllChildrenWithCleanup(true);
        struct Row { CCNode* node; float height; };
        std::vector<Row> rows;
        float total = 8.f;
        for (auto const& item : chatHistory) {
            auto row = CCNode::create();
            auto lines = wrapChatLines(item.text);
            std::vector<CCLabelBMFont*> labels;
            float bodyHeight = 0;
            for (auto const& line : lines) {
                auto label = CCLabelBMFont::create(line.empty() ? " " : line.c_str(), "chatFont.fnt");
                if (!label) continue;
                label->setAnchorPoint({0, 1});
                float width = label->getContentSize().width;
                float scale = std::min(.66f, 370.f / std::max(width, 1.f));
                label->setScale(scale);
                bodyHeight += std::max(18.f, label->getContentSize().height * scale + 2.f);
                labels.push_back(label);
            }
            bodyHeight = std::max(bodyHeight, 18.f);
            auto title = CCLabelBMFont::create(item.user ? "You" : "Dec AI", "chatFont.fnt");
            title->setAnchorPoint({0, 0});
            title->setScale(.62f);
            title->setColor(item.user ? ccc3(109, 200, 255) : ccc3(157, 220, 178));
            float rowHeight = bodyHeight + 30;
            float y = bodyHeight + 5;
            for (auto label : labels) {
                label->setPosition({8, y});
                y -= std::max(18.f, label->getContentSize().height * label->getScale() + 2.f);
                row->addChild(label);
            }
            title->setPosition({8, bodyHeight + 8});
            row->addChild(title);
            row->setAnchorPoint({0, 0});
            row->setContentSize({388.f, rowHeight});
            auto bg = CCLayerColor::create(item.user ? ccc4(42, 46, 56, 220) : ccc4(35, 38, 44, 220),
                                            388.f, rowHeight);
            row->addChild(bg, -1);
            rows.push_back({row, rowHeight});
            total += rowHeight + 5;
        }
        float height = std::max(150.f, total);
        content->setContentSize({396, height});
        float y = height - 4;
        for (auto const& row : rows) {
            y -= row.height;
            row.node->setPosition({4, y});
            content->addChild(row.node);
            y -= 5;
        }
        scroll->scrollToFromTop(std::max(0.f, height - 150.f));
        if (styleLabel) styleLabel->setString(DEC_AI_STYLES[savedStyle()]);
    }
    bool setup() {
        loadHistory();
        if (!Popup::init(440, 300)) return false;
        setTitle("Dec AI Chat");
        auto panel = CCLayerColor::create(ccc4(21, 23, 28, 230), 400, 158);
        panel->setPosition({20, 81});
        m_mainLayer->addChild(panel);
        scroll = geode::ScrollLayer::create(CCRect(22, 85, 396, 150));
        m_mainLayer->addChild(scroll, 2);
        uiLabel(m_mainLayer, "Style", {45, 260}, .62f);
        styleLabel = uiLabel(m_mainLayer, DEC_AI_STYLES[savedStyle()], {136, 260}, .62f);
        if (styleLabel->getContentSize().width * .62f > 115) styleLabel->setScale(.47f);
        auto menu = uiMenu(m_mainLayer);
        uiButton(menu, "Styles", this, menu_selector(ChatPopup::onStyles), {252, 260}, 77);
        uiButton(menu, "Settings", this, menu_selector(ChatPopup::onSettings), {355, 260}, 94);
        input = geode::TextInput::create(290, "Describe decoration...", "chatFont.fnt");
        input->setCommonFilter(geode::CommonFilter::None);
        input->setMaxCharCount(1000);
        input->setPosition({165, 48});
        m_mainLayer->addChild(input, 3);
        uiButton(menu, "Send", this, menu_selector(ChatPopup::onSend), {365, 48}, 86);
        uiLabel(m_mainLayer, "Each message places decoration. Undo is available.", {220, 18}, .52f);
        redraw();
        return true;
    }
    void onStyles(CCObject*) { if (auto p = StylePopup::create(styleLabel)) p->show(); }
    void onSettings(CCObject*) { if (auto p = SettingsPopup::create()) p->show(); }
    void onSend(CCObject*) {
        auto text = input->getString();
        if (text.find_first_not_of(" \t\r\n") == std::string::npos) return;
        if (pending.size() >= 8) { alert("Wait for the queued messages to finish."); return; }
        input->setString("");
        addHistory(true, text);
        pending.push_back({text, DEC_AI_STYLES[savedStyle()],
            geode::Mod::get()->getSavedValue<std::string>("custom-color", ""),
            geode::Mod::get()->getSavedValue<bool>("background", false)});
        redraw();
        startNext();
    }
    void startNext() {
        if (busy || closed || pending.empty()) return;
        auto msg = std::move(pending.front());
        pending.pop_front();
        auto ui = EditorUI::get();
        auto editor = LevelEditorLayer::get();
        auto snap = snapshot(ui, editor);
        if (snap.empty() || msg.text.size() > 2000) {
            addHistory(false, "Select a smaller area or shorten the message.");
            redraw();
            startNext();
            return;
        }
        std::string body = "{\"description\":" + matjson::Value(msg.text).dump(0)
            + ",\"style\":" + matjson::Value(msg.style).dump(0)
            + ",\"custom_color\":" + matjson::Value(msg.color).dump(0)
            + ",\"change_background\":" + (msg.background ? "true" : "false") + "," + snap.substr(1);
        if (body.size() > 1000000) {
            addHistory(false, "Select a smaller area.");
            redraw();
            startNext();
            return;
        }
        busy = true;
        addHistory(false, "Reading the level and generating decoration...");
        redraw();
        this->retain();
        std::thread([this, body = std::move(body), snap, ui, editor] {
            auto reply = generate(body);
            queueInMainThread([this, reply = std::move(reply), snap, ui, editor] {
                busy = false;
                if (closed || EditorUI::get() != ui || LevelEditorLayer::get() != editor) {
                    addHistory(false, "Generation canceled because the editor was closed.");
                } else if (!reply.ok) {
                    addHistory(false, reply.text);
                } else if (!validScene(reply.text)) {
                    addHistory(false, "The bridge returned invalid decoration data.");
                } else if (snapshot(ui, editor) != snap) {
                    addHistory(false, "The level or selection changed. Send the message again.");
                } else {
                    addHistory(false, reply.mode == "preset" ?
                        "Local style preset ready. Placing objects..." : "Decoration ready. Placing objects...");
                    auto created = editor->createObjectsFromString(reply.text, true, false);
                    if (created && created->count()) {
                        editor->dirtifyTriggers();
                        editor->addToUndoList(UndoObject::createWithArray(created, UndoCommand::Paste), false);
                        ui->updateButtons();
                        addHistory(false, "Placed " + std::to_string(created->count()) + " objects. Use Undo to remove them.");
                    } else addHistory(false, "No objects were placed.");
                }
                if (!closed) { redraw(); startNext(); }
                this->release();
            });
        }).detach();
    }
public:
    void onClose(CCObject* sender) override {
        closed = true;
        if (!pending.empty()) {
            pending.clear();
            addHistory(false, "Queued messages were canceled when the chat closed.");
        }
        Popup::onClose(sender);
    }
    static ChatPopup* create() {
        auto p = new ChatPopup();
        if (p->setup()) { p->autorelease(); return p; }
        delete p;
        return nullptr;
    }
};
