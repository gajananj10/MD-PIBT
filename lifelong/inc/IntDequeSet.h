#pragma once
#include <algorithm>
#include <cstddef>
#include <iostream>
#include <list>
#include <stdexcept>
#include <vector>

class IntDequeSet {
public:
    IntDequeSet() : N_(0) {
    }
    explicit IntDequeSet(std::size_t N) : N_(N), present_(N, false), loc_(N) {
    }

    // Push an element to the back. If already present, move it to the back.
    // --- Inserts (O(1)) ---
    bool push_back(int x) {
        if (!valid(x))
            return false;
        if (present_[x]) {
            // Move to back
            q_.erase(loc_[x]);
            std::list<int>::iterator it = q_.insert(q_.end(), x);
            loc_[x] = it;
            return true;
        } else {
            std::list<int>::iterator it = q_.insert(q_.end(), x);
            loc_[x] = it;
            present_[x] = true;
            return true;
        }
    }

    // Push an element to the front. If already present, move it to the front.
    // O(1)
    bool push_front(int x) {
        if (!valid(x))
            return false;
        if (present_[x]) {
            // Move to front
            q_.erase(loc_[x]);
            std::list<int>::iterator it = q_.insert(q_.begin(), x);
            loc_[x] = it;
            return true;
        } else {
            std::list<int>::iterator it = q_.insert(q_.begin(), x);
            loc_[x] = it;
            present_[x] = true;
            return true;
        }
    }

    // --- Pops (O(1); throw if empty) ---
    int pop_front() {
        if (q_.empty())
            throw std::out_of_range("IntDequeSet::pop_front: empty");
        int x = q_.front();
        q_.pop_front();
        present_[x] = false;
        return x;
    }

    int pop_back() {
        if (q_.empty())
            throw std::out_of_range("IntDequeSet::pop_back: empty");
        int x = q_.back();
        q_.pop_back();
        present_[x] = false;
        return x;
    }

    // --- Random erase by value (O(1)) ---
    bool erase(int x) {
        if (!valid(x) || !present_[x])
            return false;
        q_.erase(loc_[x]);
        present_[x] = false;
        return true;
    }

    // --- Accessors (STL-style; throw if empty/missing) ---
    int& front() {
        if (q_.empty())
            throw std::out_of_range("IntDequeSet::front: empty");
        return q_.front();
    }
    const int& front() const {
        if (q_.empty())
            throw std::out_of_range("IntDequeSet::front: empty");
        return q_.front();
    }

    int& back() {
        if (q_.empty())
            throw std::out_of_range("IntDequeSet::back: empty");
        return q_.back();
    }
    const int& back() const {
        if (q_.empty())
            throw std::out_of_range("IntDequeSet::back: empty");
        return q_.back();
    }

    // Like unordered_map::at: throws if not present
    int& at(int x) {
        if (!contains(x))
            throw std::out_of_range("IntDequeSet::at: key not present");
        return *loc_[x];
    }
    const int& at(int x) const {
        if (!contains(x))
            throw std::out_of_range("IntDequeSet::at: key not present");
        return *loc_[x];
    }

    // --- Queries ---
    bool contains(int x) const {
        return valid(x) && present_[x];
    }
    bool empty() const {
        return q_.empty();
    }
    std::size_t size() const {
        return q_.size();
    }
    std::size_t capacity() const {
        return N_;
    }

    void clear() {
        q_.clear();
        std::fill(present_.begin(), present_.end(), false);
        // loc_ entries become dangling; guarded by present_[x].
    }

    // --- Range-based for loop support ---
    std::list<int>::iterator begin() {
        return q_.begin();
    }
    std::list<int>::iterator end() {
        return q_.end();
    }
    std::list<int>::const_iterator begin() const {
        return q_.begin();
    }
    std::list<int>::const_iterator end() const {
        return q_.end();
    }
    std::list<int>::const_iterator cbegin() const {
        return q_.cbegin();
    }
    std::list<int>::const_iterator cend() const {
        return q_.cend();
    }

private:
    bool valid(int x) const {
        return x >= 0 && static_cast<std::size_t>(x) < N_;
    }

    std::size_t N_;
    std::list<int> q_;           // order
    std::vector<bool> present_;  // membership flag

    // id -> iterator (valid iff present_[id])
    std::vector<std::list<int>::iterator> loc_;
};
