#include <iostream>
#include <vector>
#include <queue>
#include <chrono>
#include <cstdlib>
#include <ctime>
#include <thread>
#include <pthread.h>
#include <semaphore.h>
#include <iomanip>
#include <sstream>

typedef std::chrono::high_resolution_clock Clock;

const int NUM_PHIL = 5;
const int SESSIONS = 3;

enum State { TRANQUIL, THIRSTY, DRINKING };
enum MsgType { REQ, BOTTLE };

struct Edge {
    int u, v;
};

std::vector<Edge> edges = {
    {0, 1}, {1, 2}, {2, 3}, {3, 4}, {4, 0}, {0, 2}
};

struct Message {
    MsgType type;
    int from;
    int edge_id;
    int s_num;
    std::vector<int> vc;
};

struct Philosopher {
    int id;
    State state = TRANQUIL;
    int s_num = 0;
    int max_rec = 0;
    std::vector<int> incident_edges;
    std::vector<bool> need;
    std::vector<bool> hold_b;
    std::vector<bool> hold_req;
    std::vector<int> vc;

    pthread_mutex_t mtx;
    pthread_cond_t cv;
    sem_t msg_sem;
    std::queue<Message> inbox;
};

Philosopher phils[NUM_PHIL];
pthread_mutex_t print_mtx = PTHREAD_MUTEX_INITIALIZER;

std::string vc_str(const std::vector<int>& vc) {
    std::ostringstream oss;
    oss << "[";
    for (size_t i = 0; i < vc.size(); ++i) {
        if (i > 0) oss << ", ";
        oss << vc[i];
    }
    oss << "]";
    return oss.str();
}

void log_event(const std::string& msg, const std::vector<int>& vc) {
    pthread_mutex_lock(&print_mtx);
    std::cout << std::left << std::setw(42) << msg << " | VC=" << vc_str(vc) << std::endl;
    pthread_mutex_unlock(&print_mtx);
}

int other_end(int edge_id, int me) {
    return edges[edge_id].u == me ? edges[edge_id].v : edges[edge_id].u;
}

void send_msg(MsgType type, int from, int to, int edge_id, int s_num, const std::vector<int>& vc) {
    pthread_mutex_lock(&phils[to].mtx);
    phils[to].inbox.push({type, from, edge_id, s_num, vc});
    pthread_mutex_unlock(&phils[to].mtx);
    sem_post(&phils[to].msg_sem);
}

struct OutMsg {
    MsgType type;
    int to;
    int edge_id;
    int s_num;
    std::vector<int> vc;
};

// R5 & R6: Handle incoming REQ or BOTTLE
void handle_message(Philosopher& p, const Message& m, std::vector<OutMsg>& out) {
    for (int i = 0; i < NUM_PHIL; ++i)
        p.vc[i] = std::max(p.vc[i], m.vc[i]);
    p.vc[p.id]++;

    int e = m.edge_id;
    int v = m.from;

    if (m.type == REQ) {
        p.hold_req[e] = true;
        p.max_rec = std::max(p.max_rec, m.s_num);
        bool lower_ext = (m.s_num < p.s_num) || (m.s_num == p.s_num && v < p.id);
        if (!p.need[e] || (p.state == THIRSTY && lower_ext)) {
            if (p.hold_b[e]) {
                p.hold_b[e] = false;
                p.vc[p.id]++;
                out.push_back({BOTTLE, v, e, 0, p.vc});
                // R4: if still thirsty and need this bottle, immediately send REQ
                if (p.state == THIRSTY && p.need[e] && p.hold_req[e]) {
                    p.hold_req[e] = false;
                    p.vc[p.id]++;
                    out.push_back({REQ, v, e, p.s_num, p.vc});
                }
            }
        }
    } else if (m.type == BOTTLE) {
        p.hold_b[e] = true;
        pthread_cond_signal(&p.cv);
    }
}

void* msg_listener(void* arg) {
    int id = *(int*)arg;
    Philosopher& p = phils[id];
    while (true) {
        sem_wait(&p.msg_sem);
        pthread_mutex_lock(&p.mtx);
        if (p.inbox.empty()) {
            pthread_mutex_unlock(&p.mtx);
            break;
        }
        Message m = p.inbox.front();
        p.inbox.pop();
        std::vector<OutMsg> out;
        handle_message(p, m, out);
        pthread_mutex_unlock(&p.mtx);
        for (auto& om : out) {
            send_msg(om.type, id, om.to, om.edge_id, om.s_num, om.vc);
        }
    }
    return nullptr;
}

bool has_all_needed(const Philosopher& p) {
    for (int e : p.incident_edges) {
        if (p.need[e] && !p.hold_b[e]) return false;
    }
    return true;
}

void* philosopher_thread(void* arg) {
    int id = *(int*)arg;
    Philosopher& p = phils[id];

    for (int s = 1; s <= SESSIONS; ++s) {
        std::this_thread::sleep_for(std::chrono::milliseconds(rand() % 20 + 10));

        // R1: Become thirsty & R4: Request missing bottles
        pthread_mutex_lock(&p.mtx);
        p.state = THIRSTY;
        std::fill(p.need.begin(), p.need.end(), false);
        int picked = 0;
        for (int e : p.incident_edges) {
            if (rand() % 2 == 0) {
                p.need[e] = true;
                picked++;
            }
        }
        if (picked == 0) p.need[p.incident_edges[0]] = true;

        p.s_num = p.max_rec + 1;
        p.vc[id]++;
        log_event("Phil " + std::to_string(id) + " thirsty (s=" + std::to_string(p.s_num) + ")", p.vc);

        std::vector<std::tuple<int, int, std::vector<int>>> reqs;
        for (int e : p.incident_edges) {
            if (p.need[e] && !p.hold_b[e] && p.hold_req[e]) {
                p.hold_req[e] = false;
                p.vc[id]++;
                reqs.push_back({e, p.s_num, p.vc});
            }
        }
        pthread_mutex_unlock(&p.mtx);

        for (auto& r : reqs) {
            int e = std::get<0>(r);
            send_msg(REQ, id, other_end(e, id), e, std::get<1>(r), std::get<2>(r));
        }

        // R2: Wait via monitor until all needed bottles are held, then start drinking
        pthread_mutex_lock(&p.mtx);
        while (!has_all_needed(p)) {
            pthread_cond_wait(&p.cv, &p.mtx);
        }
        p.state = DRINKING;
        p.vc[id]++;
        log_event("Phil " + std::to_string(id) + " DRINKING (s=" + std::to_string(p.s_num) + ")", p.vc);
        pthread_mutex_unlock(&p.mtx);

        std::this_thread::sleep_for(std::chrono::milliseconds(rand() % 20 + 10));

        // R3: Become tranquil and honor deferred requests
        pthread_mutex_lock(&p.mtx);
        p.state = TRANQUIL;
        std::vector<std::pair<int, std::vector<int>>> sends;
        for (int e : p.incident_edges) {
            if (p.need[e]) {
                p.need[e] = false;
                if (p.hold_req[e] && p.hold_b[e]) {
                    p.hold_b[e] = false;
                    p.vc[id]++;
                    sends.push_back({e, p.vc});
                }
            }
        }
        p.vc[id]++;
        log_event("Phil " + std::to_string(id) + " tranquil (s=" + std::to_string(p.s_num) + ")", p.vc);
        pthread_mutex_unlock(&p.mtx);

        for (auto& snd : sends) {
            send_msg(BOTTLE, id, other_end(snd.first, id), snd.first, 0, snd.second);
        }
    }
    return nullptr;
}

int main() {
    srand(static_cast<unsigned int>(time(nullptr)));
    auto t1 = Clock::now();

    int E = static_cast<int>(edges.size());
    for (int i = 0; i < NUM_PHIL; ++i) {
        phils[i].id = i;
        phils[i].need.assign(E, false);
        phils[i].hold_b.assign(E, false);
        phils[i].hold_req.assign(E, false);
        phils[i].vc.assign(NUM_PHIL, 0);
        pthread_mutex_init(&phils[i].mtx, nullptr);
        pthread_cond_init(&phils[i].cv, nullptr);
        sem_init(&phils[i].msg_sem, 0, 0);
    }

    // Initially: for each bottle b on (u, v), one holds b and the other holds req_b
    for (int e = 0; e < E; ++e) {
        int u = edges[e].u, v = edges[e].v;
        phils[u].incident_edges.push_back(e);
        phils[v].incident_edges.push_back(e);
        int holder = std::min(u, v);
        int requester = std::max(u, v);
        phils[holder].hold_b[e] = true;
        phils[requester].hold_req[e] = true;
    }

    pthread_t p_threads[NUM_PHIL], m_threads[NUM_PHIL];
    int ids[NUM_PHIL];
    for (int i = 0; i < NUM_PHIL; ++i) {
        ids[i] = i;
        pthread_create(&m_threads[i], nullptr, msg_listener, &ids[i]);
        pthread_create(&p_threads[i], nullptr, philosopher_thread, &ids[i]);
    }

    for (int i = 0; i < NUM_PHIL; ++i) {
        pthread_join(p_threads[i], nullptr);
    }

    for (int i = 0; i < NUM_PHIL; ++i) {
        sem_post(&phils[i].msg_sem);
        pthread_join(m_threads[i], nullptr);
    }

    auto t2 = Clock::now();
    std::cout << "Delta t2-t1: "
              << std::chrono::duration_cast<std::chrono::nanoseconds>(t2 - t1).count()
              << " nanoseconds" << std::endl;
    return 0;
}
