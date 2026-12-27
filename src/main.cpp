#define NOMINMAX
#include <windows.h>
#include <winhttp.h>
#include <Geode/Geode.hpp>
#include <Geode/binding/GameObject.hpp>
#include <Geode/binding/LevelEditorLayer.hpp>
#include <Geode/binding/UndoObject.hpp>
#include <Geode/modify/EditorUI.hpp>
#include <Geode/ui/Popup.hpp>
#include <Geode/ui/TextInput.hpp>
#include <Geode/loader/Loader.hpp>
#include <algorithm>
#include <cmath>
#include <iomanip>
#include <locale>
#include <set>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

using namespace geode::prelude;
using geode::CommonFilter;
using geode::Notification;
using geode::NotificationIcon;
using geode::Popup;
using geode::TextInput;
using geode::createQuickPopup;
using geode::queueInMainThread;

namespace {
bool busy = false;

void alert(char const* message) {
    FLAlertLayer::create("Dec AI", message, "OK")->show();
}

void addIDs(std::set<int>& out, std::string const& value, bool list) {
    std::istringstream in(value.substr(0, value.find(';')));
    std::string part;
    while (std::getline(in, part, '.')) {
        try {
            size_t end = 0;
            int n = std::stoi(part, &end);
            if (end == part.size() && n > 0 && n <= 9999) out.insert(n);
        } catch (...) {}
        if (!list) break;
    }
}

void readIDs(std::string const& saved, std::set<int>& groups, std::set<int>& colors) {
    std::istringstream in(saved);
    std::string key, value;
    while (std::getline(in, key, ',') && std::getline(in, value, ',')) {
        if (key == "57") addIDs(groups, value, true);
        else if (key == "33" || key == "51" || key == "71") addIDs(groups, value, false);
        if (key == "21" || key == "22" || key == "23" || key == "50") addIDs(colors, value, false);
    }
}

std::string numbers(std::set<int> const& ids) {
    std::string out = "[";
    for (int n : ids) {
        if (out.size() > 1) out += ",";
        out += std::to_string(n);
    }
    return out + "]";
}

std::string snapshot(EditorUI* ui, LevelEditorLayer* editor) {
    if (!ui || !editor || !editor->m_objects) return {};
    std::set<GameObject*> selected;
    if (auto arr = ui->getSelectedObjects()) {
        for (unsigned i = 0; i < arr->count(); ++i)
            selected.insert(static_cast<GameObject*>(arr->objectAtIndex(i)));
    }
    if (selected.empty() && ui->m_selectedObject) selected.insert(ui->m_selectedObject);
    std::set<int> groups, colors;
    std::ostringstream out;
    out.imbue(std::locale::classic());
    out << std::fixed << std::setprecision(3) << "{\"objects\":[";
    unsigned count = 0;
    auto all = editor->m_objects;
    for (unsigned i = 0; i < all->count(); ++i) {
        auto obj = static_cast<GameObject*>(all->objectAtIndex(i));
        if (!obj) continue;
        std::string saved = obj->getSaveString(editor);
        readIDs(saved, groups, colors);
        if ((!selected.empty() && !selected.count(obj)) || obj->m_isTrigger) continue;
        if (++count > 3000) return {};
        auto pos = obj->getPosition();
        auto rect = obj->getObjectRect();
        if (!std::isfinite(pos.x) || !std::isfinite(pos.y) ||
            !std::isfinite(rect.size.width) || !std::isfinite(rect.size.height)) return {};
        float w = std::clamp(rect.size.width, 1.f, 300.f);
        float h = std::clamp(rect.size.height, 1.f, 300.f);
        if (count > 1) out << ",";
        out << "{\"x\":" << pos.x << ",\"y\":" << pos.y
            << ",\"w\":" << w << ",\"h\":" << h << "}";
    }
    if (!count) return {};
    out << "],\"used_groups\":" << numbers(groups)
        << ",\"used_colors\":" << numbers(colors) << "}";
    return out.str();
}

struct HttpHandle {
    HINTERNET h = nullptr;
    explicit HttpHandle(HINTERNET value) : h(value) {}
    ~HttpHandle() { if (h) WinHttpCloseHandle(h); }
    HttpHandle(HttpHandle const&) = delete;
    HttpHandle& operator=(HttpHandle const&) = delete;
};

struct Reply { bool ok; std::string text; };

Reply generate(std::string const& body) {
    HttpHandle session(WinHttpOpen(L"DecAI/0.1", WINHTTP_ACCESS_TYPE_NO_PROXY,
                                 WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0));
    if (!session.h) return {false, "Cannot initialize HTTP."};
    WinHttpSetTimeouts(session.h, 5000, 5000, 10000, 310000);
    HttpHandle connection(WinHttpConnect(session.h, L"127.0.0.1", 8765, 0));
    if (!connection.h) return {false, "Start bridge.py first."};
    HttpHandle request(WinHttpOpenRequest(connection.h, L"POST", L"/generate", nullptr,
                                          WINHTTP_NO_REFERER, WINHTTP_DEFAULT_ACCEPT_TYPES, 0));
    if (!request.h) return {false, "Cannot open local request."};
    auto size = static_cast<DWORD>(body.size());
    if (!WinHttpSendRequest(request.h, L"Content-Type: application/json\r\n", -1L,
                            const_cast<char*>(body.data()), size, size, 0) ||
        !WinHttpReceiveResponse(request.h, nullptr))
        return {false, "Start bridge.py and Ollama first."};
    DWORD status = 0, statusSize = sizeof(status);
    WinHttpQueryHeaders(request.h, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER,
                        WINHTTP_HEADER_NAME_BY_INDEX, &status, &statusSize, WINHTTP_NO_HEADER_INDEX);
    std::string result;
    char buf[8192];
    DWORD got = 0;
    while (true) {
        if (!WinHttpReadData(request.h, buf, sizeof(buf), &got)) return {false, "Local request failed."};
        if (!got) break;
        result.append(buf, got);
        if (result.size() > 1000000) return {false, "Response too large."};
    }
    return {status == 200, result};
}

bool validScene(std::string const& scene) {
    static std::set<int> const ids = {
        85,86,87,899,901,1006,1011,1346,1764,1766,1839,1840,
        1853,1855,1886,1887,1888,1893
    };
    static std::set<int> const keys = {1,2,3,7,8,9,10,21,22,23,24,28,29,32,34,51,52,57,68,71,45,46,47};
    if (scene.empty() || scene.back() != ';') return false;
    std::istringstream lines(scene);
    std::string line;
    int count = 0;
    while (std::getline(lines, line, ';')) {
        if (line.empty() || ++count > 300) return false;
        std::istringstream fields(line);
        std::string k, v;
        bool first = true;
        while (std::getline(fields, k, ',') && std::getline(fields, v, ',')) {
            if (k.empty() || v.empty() ||
                k.find_first_not_of("0123456789") != std::string::npos ||
                v.find_first_not_of("0123456789.-") != std::string::npos) return false;
            try {
                int key = std::stoi(k);
                if (!keys.count(key)) return false;
                if (first && (key != 1 || !ids.count(std::stoi(v)))) return false;
            } catch (...) { return false; }
            first = false;
        }
        if (first) return false;
    }
    return count > 0;
}

void beginGeneration(std::string description) {
    if (busy) { alert("Dec AI is already generating."); return; }
    auto ui = EditorUI::get();
    auto editor = LevelEditorLayer::get();
    auto snap = snapshot(ui, editor);
    if (snap.empty()) {
        alert("Select a smaller structure in the editor first. Maximum: 3000 objects.");
        return;
    }
    if (description.empty() || description.size() > 2000) {
        alert("Enter a description (up to 2000 bytes).");
        return;
    }
    auto body = "{\"description\":" + matjson::Value(description).dump(0) + "," + snap.substr(1);
    if (body.size() > 1000000) { alert("Select a smaller area."); return; }
    busy = true;
    Notification::create("Dec AI: generating...", NotificationIcon::Info)->show();
    std::thread([body = std::move(body), snap = std::move(snap), ui, editor] {
        auto reply = generate(body);
        queueInMainThread([reply = std::move(reply), snap, ui, editor] {
            busy = false;
            if (EditorUI::get() != ui || LevelEditorLayer::get() != editor) return;
            if (!reply.ok) { alert(reply.text.c_str()); return; }
            if (!validScene(reply.text)) { alert("Invalid decoration data."); return; }
            createQuickPopup(
                "Dec AI", "Decoration is ready. Place it in the current level?",
                "Cancel", "Place",
                [scene = reply.text, snap, ui, editor](FLAlertLayer*, bool confirm) {
                    if (!confirm) return;
                    if (EditorUI::get() != ui || LevelEditorLayer::get() != editor) return;
                    if (snapshot(ui, editor) != snap) {
                        alert("The level or selection changed. Generate again.");
                        return;
                    }
                    auto created = editor->createObjectsFromString(gd::string(scene), true, false);
                    if (!created || !created->count()) { alert("No objects were placed."); return; }
                    editor->dirtifyTriggers();
                    editor->addToUndoList(UndoObject::createWithArray(created, UndoCommand::Paste), false);
                    ui->deselectAll();
                    ui->selectObjects(created, true);
                    ui->updateButtons();
                    Notification::create("Dec AI: decoration placed", NotificationIcon::Success)->show();
                }
            );
        });
    }).detach();
}

class PromptPopup : public Popup {
    TextInput* input = nullptr;
    bool setup() {
        if (!Popup::init(420.f, 255.f)) return false;
        setTitle("Dec AI Decorator");
        auto hint = CCLabelBMFont::create("Describe the decoration and effects", "chatFont.fnt");
        hint->setScale(.8f);
        hint->setPosition({210.f, 202.f});
        m_mainLayer->addChild(hint);
        input = TextInput::createMultiline({350.f, 105.f}, "Aquarium, water, bubbles...", "chatFont.fnt");
        input->setCommonFilter(CommonFilter::Text);
        input->setMaxCharCount(1000);
        input->setPosition({210.f, 138.f});
        m_mainLayer->addChild(input);
        auto button = CCMenuItemSpriteExtra::create(
            ButtonSprite::create("Generate"), this, menu_selector(PromptPopup::onGenerate)
        );
        button->setPosition({210.f, 40.f});
        m_buttonMenu->addChild(button);
        return true;
    }
    void onGenerate(CCObject*) {
        auto description = input->getString();
        onClose(nullptr);
        beginGeneration(std::move(description));
    }
public:
    static PromptPopup* create() {
        auto p = new PromptPopup();
        if (p->setup()) { p->autorelease(); return p; }
        delete p;
        return nullptr;
    }
};
}

class $modify(DecAIEditorUI, EditorUI) {
    bool init(LevelEditorLayer* editor) {
        if (!EditorUI::init(editor)) return false;
        auto menu = CCMenu::create();
        menu->setPosition({0.f, 0.f});
        auto button = CCMenuItemSpriteExtra::create(
            ButtonSprite::create("Dec AI"), this, menu_selector(DecAIEditorUI::onDecAI)
        );
        button->setScale(.55f);
        auto size = CCDirector::get()->getWinSize();
        button->setPosition({size.width - 48.f, size.height - 75.f});
        menu->addChild(button);
        this->addChild(menu, 50);
        return true;
    }
    void onDecAI(CCObject*) {
        if (busy) { alert("Dec AI is already generating."); return; }
        if (auto popup = PromptPopup::create()) popup->show();
    }
};

