#include <iostream>
#include <fstream>
#include <string>
#include <vector>
#include <cstdio>
#include <regex>

int main() {
    std::vector<std::string> domains = {
        "grok.com", "deepsik.com", "chatgpt.com", "google.com",
        "yandex.com", "claude.com", "youtube.com", "microsoft.com",
        "gmail.com", "xbox.com"
    };

    std::ofstream csv("ping_results.csv");
    if (!csv.is_open()) {
        std::cerr << "couldnt create ping_results.csv\n";
        return 1;
    }

    csv << "domen,ip,RTT,maxTTL,loss\n";

    char buffer[512];           
    std::string output;

    for (const auto& domain : domains) {
        std::string cmd = "chcp 437 >nul && ping -n 4 " + domain;
        output.clear();

        FILE* pipe = popen(cmd.c_str(), "r");
        if (!pipe) {
            std::cerr << "error popen: " << domain << "\n";
            csv << domain << ",ERROR,ERROR,ERROR,ERROR\n";
            continue;
        }

        while (fgets(buffer, sizeof(buffer), pipe) != nullptr) {
            output += buffer;
        }
        pclose(pipe);

        std::string ip       = "not found";
        std::string rtt_avg  = "—";
        std::string max_ttl  = "—";
        std::string loss_pct = "100";

        std::smatch m;

        // 1. IP 
        std::regex ip_re(R"(\[([0-9]{1,3}(?:\.[0-9]{1,3}){3})\])");
        if (std::regex_search(output, m, ip_re) && m.size() > 1) {
            ip = m[1].str();
        }

        // 2. Процент потерь 
        std::regex loss_re(R"(\((\d+)% loss\))");
        if (std::regex_search(output, m, loss_re) && m.size() > 1) {
            loss_pct = m[1].str();
        }

        // 3. Среднее RTT
        std::regex rtt_re(R"(Average\s*=\s*(\d+)ms)");
        if (std::regex_search(output, m, rtt_re) && m.size() > 1) {
            rtt_avg = m[1].str();
        }

        // 4. Максимальный TTL
        int max_ttl_val = -1;
        std::regex ttl_re(R"(TTL=(\d+))");
        auto begin = output.cbegin();
        auto end   = output.cend();
        while (std::regex_search(begin, end, m, ttl_re)) {
            if (m.size() > 1) {
                try {
                    int ttl = std::stoi(m[1].str());
                    if (ttl > max_ttl_val) {
                        max_ttl_val = ttl;
                    }
                } catch (...) {
                    // игнорируем некорректные числа
                }
            }
            begin = m.suffix().first;
        }
        if (max_ttl_val != -1) {
            max_ttl = std::to_string(max_ttl_val);
        }

        // Запись в CSV
        csv << domain << "," << ip << "," << rtt_avg << ","
            << max_ttl << "," << loss_pct << "\n";

        std::cout << domain << ": "
                  << "ip="    << ip       << ", "
                  << "RTT="   << rtt_avg  << ", "
                  << "maxTTL="<< max_ttl  << ", "
                  << "loss="  << loss_pct << "%\n";
    }

    csv.close();
    std::cout << "\nresults in ping_results.csv\n";
    return 0;
}