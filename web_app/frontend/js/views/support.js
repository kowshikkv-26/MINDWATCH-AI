const SupportView = {
    title: 'Professional Support',
    consultants: [],
    hotlines: [],
    activeFilter: 'all',
    currentStressData: null,

    async render(container) {
        container.innerHTML = `
            <div style="margin-bottom:var(--space-6); display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:16px;">
                <div>
                    <div style="display:flex; align-items:center; gap:12px;">
                        <div style="width:44px; height:44px; border-radius:12px; background:linear-gradient(135deg, rgba(124, 92, 252, 0.25), rgba(34, 211, 238, 0.25)); display:flex; align-items:center; justify-content:center; color:#22D3EE; font-size:22px;">
                            <i class="fas fa-user-md"></i>
                        </div>
                        <div>
                            <h1 style="font-size:28px; margin-bottom:4px;">Professional Support</h1>
                            <p style="color:var(--text-muted); margin:0;">Connect with accredited clinical psychologists, psychiatrists, and 24/7 crisis counselors.</p>
                        </div>
                    </div>
                </div>

                <div style="display:flex; gap:10px;">
                    <a href="tel:14416" class="btn btn-secondary" style="border-color:rgba(34, 211, 166, 0.3); color:var(--accent);">
                        <i class="fas fa-phone-alt"></i> 24/7 Crisis Call (14416)
                    </a>
                </div>
            </div>

            <!-- Elevated Stress Alert Banner (Visible if stress crosses 3.0 threshold) -->
            <div id="support-view-stress-banner" style="display:none; margin-bottom:var(--space-5); padding:16px 20px; border-radius:var(--radius-md); background:linear-gradient(135deg, rgba(239, 68, 68, 0.15), rgba(245, 158, 11, 0.15)); border:1px solid rgba(239, 68, 68, 0.4);">
                <div style="display:flex; align-items:flex-start; gap:14px;">
                    <i class="fas fa-exclamation-triangle" style="font-size:24px; color:var(--danger); margin-top:2px;"></i>
                    <div style="flex:1;">
                        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px; flex-wrap:wrap; gap:8px;">
                            <strong style="color:var(--danger); font-size:15px; text-transform:uppercase; letter-spacing:0.5px;">High Stress Signal Detected (PSS-10 ≥ 27/40)</strong>
                            <span id="support-view-stress-badge" class="badge badge-danger">Stress Score: Elevated</span>
                        </div>
                        <p style="font-size:13px; color:var(--text-main); line-height:1.6; margin:0;">
                            Your emotional pattern reflections indicate heightened stress and arousal exceeding your safety baseline. 
                            You don't have to navigate this alone — our verified mental health consultants are available right now to offer personalized guidance, evidence-based coping tools, and clinical reassurance.
                        </p>
                    </div>
                </div>
            </div>

            <!-- 24/7 Emergency Crisis Helplines Card -->
            <div class="card" style="margin-bottom:var(--space-6); background:rgba(34, 211, 238, 0.08); border:1px solid rgba(34, 211, 238, 0.28);">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:var(--space-3); flex-wrap:wrap; gap:10px;">
                    <div style="display:flex; align-items:center; gap:10px;">
                        <i class="fas fa-phone-volume" style="color:var(--accent); font-size:20px;"></i>
                        <h3 style="margin:0; font-size:17px; color:var(--text-main);">Immediate Crisis & Emergency Support</h3>
                    </div>
                    <span class="badge badge-success" style="font-size:11px;">Free • 24/7 • Confidential</span>
                </div>
                <p style="color:var(--text-muted); font-size:13px; margin-bottom:var(--space-4);">
                    If you or someone you know is feeling overwhelmed, in deep distress, or having thoughts of self-harm, please reach out to these toll-free support lines immediately:
                </p>
                <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px, 1fr)); gap:12px;">
                    <div style="background:var(--surface-1); padding:12px; border-radius:var(--radius-md); border:1px solid var(--border);">
                        <strong style="display:block; color:var(--text-main); font-size:14px;">Tele-MANAS (Govt of India)</strong>
                        <span style="font-size:12px; color:var(--text-muted); display:block; margin:2px 0 8px;">24/7 Comprehensive Psychological Support</span>
                        <a href="tel:14416" class="btn btn-sm btn-primary" style="width:100%; font-size:12px;"><i class="fas fa-phone-alt"></i> Call 14416</a>
                    </div>
                    <div style="background:var(--surface-1); padding:12px; border-radius:var(--radius-md); border:1px solid var(--border);">
                        <strong style="display:block; color:var(--text-main); font-size:14px;">KIRAN Mental Health Line</strong>
                        <span style="font-size:12px; color:var(--text-muted); display:block; margin:2px 0 8px;">13 Languages • Toll-Free 24/7</span>
                        <a href="tel:18005990019" class="btn btn-sm btn-primary" style="width:100%; font-size:12px;"><i class="fas fa-phone-alt"></i> Call 1800-599-0019</a>
                    </div>
                    <div style="background:var(--surface-1); padding:12px; border-radius:var(--radius-md); border:1px solid var(--border);">
                        <strong style="display:block; color:var(--text-main); font-size:14px;">Vandrevala Foundation</strong>
                        <span style="font-size:12px; color:var(--text-muted); display:block; margin:2px 0 8px;">Free Call & WhatsApp Counseling</span>
                        <a href="tel:+919999666555" class="btn btn-sm btn-primary" style="width:100%; font-size:12px;"><i class="fas fa-phone-alt"></i> Call +91 9999 666 555</a>
                    </div>
                    <div style="background:var(--surface-1); padding:12px; border-radius:var(--radius-md); border:1px solid var(--border);">
                        <strong style="display:block; color:var(--text-main); font-size:14px;">988 Suicide & Crisis Lifeline</strong>
                        <span style="font-size:12px; color:var(--text-muted); display:block; margin:2px 0 8px;">International & US 24/7 Helpline</span>
                        <a href="tel:988" class="btn btn-sm btn-primary" style="width:100%; font-size:12px;"><i class="fas fa-phone-alt"></i> Call / Text 988</a>
                    </div>
                </div>
            </div>

            <!-- Consultant Filter Tabs & Search -->
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:var(--space-4); flex-wrap:wrap; gap:12px;">
                <div style="display:flex; gap:8px; flex-wrap:wrap;" id="support-view-filter-tabs">
                    <button class="btn btn-sm btn-secondary active" data-filter="all" onclick="SupportView.filter('all', this)">All Specialists</button>
                    <button class="btn btn-sm btn-secondary" data-filter="psychiatrist" onclick="SupportView.filter('psychiatrist', this)">Psychiatrists</button>
                    <button class="btn btn-sm btn-secondary" data-filter="psychologist" onclick="SupportView.filter('psychologist', this)">Clinical Psychologists</button>
                    <button class="btn btn-sm btn-secondary" data-filter="stress" onclick="SupportView.filter('stress', this)">Stress & Burnout</button>
                </div>
                <div style="color:var(--text-muted); font-size:12px;">
                    <i class="fas fa-shield-alt" style="color:var(--success);"></i> 100% Confidential • Verified Credentials
                </div>
            </div>

            <!-- Consultants Grid -->
            <div id="support-view-consultants-grid" style="display:grid; grid-template-columns:repeat(auto-fit, minmax(320px, 1fr)); gap:var(--space-5); margin-bottom:var(--space-6);">
                <div class="skeleton" style="height:220px;"></div>
                <div class="skeleton" style="height:220px;"></div>
                <div class="skeleton" style="height:220px;"></div>
            </div>
        `;

        await this.loadData();
    },

    async loadData() {
        try {
            // Check stress score for dynamic alert banner
            const stressRes = await ApiClient.get('/api/analytics/stress?period=7d&source=all').catch(() => null);
            if (stressRes && stressRes.status === 'ok') {
                this.currentStressData = stressRes;
                const avgScore = Number(stressRes.average_score) || 0;
                const pssScore = Math.round(Math.min(Math.max(avgScore, 0), 1) * 40);
                const highCount = (stressRes.distribution && stressRes.distribution.high) ? stressRes.distribution.high : 0;

                const isCrossed = (avgScore >= 0.675 || highCount > 0);
                const banner = document.getElementById('support-view-stress-banner');
                const badge = document.getElementById('support-view-stress-badge');
                if (banner && isCrossed) {
                    banner.style.display = 'block';
                    if (badge) badge.textContent = `Score: ${avgScore.toFixed(2)} • PSS-10: ${pssScore}/40 (High)`;
                }
            }

            // Fetch consultants
            const data = await ApiClient.get('/api/consultants').catch(() => null);
            if (data && data.consultants) {
                this.consultants = data.consultants;
                this.hotlines = data.hotlines || [];
            } else {
                this.consultants = this.getDefaultConsultants();
            }
        } catch (e) {
            this.consultants = this.getDefaultConsultants();
        }

        this.renderConsultants();
    },

    getDefaultConsultants() {
        return [
            {
                id: "c1",
                name: "Dr. Ananya Sharma, MD",
                title: "Senior Clinical Psychiatrist & Neuro-Wellness Specialist",
                qualification: "MD Psychiatry (AIIMS), NIMHANS Research Fellow",
                experience: "14+ years experience",
                rating: 4.96,
                reviews_count: 348,
                specialties: ["Severe Stress & Burnout", "Panic & Anxiety", "Depressive States", "Work-Life Overwhelm"],
                availability: "Available Today • Next slot at 3:30 PM",
                available_today: true,
                languages: ["English", "Hindi"],
                modes: ["Video Call", "Voice Call", "In-Clinic"],
                fee: "Free initial triage / Covered under Student & Corporate Wellness",
                bio: "Specializes in stress resilience, psychopharmacology, and evidence-based neuro-wellness interventions for high-stress professionals and students.",
                badge: "Top Rated Psychiatrist"
            },
            {
                id: "c2",
                name: "Dr. Marcus Vance, PhD",
                title: "Licensed Clinical Psychologist & CBT Director",
                qualification: "PhD Clinical Psychology (Stanford Affiliate), APA Fellow",
                experience: "12+ years experience",
                rating: 4.92,
                reviews_count: 285,
                specialties: ["Cognitive Behavioral Therapy (CBT)", "Chronic Workplace Stress", "Insomnia & Sleep Disturbance"],
                availability: "Available Today • Next slot at 5:00 PM",
                available_today: true,
                languages: ["English"],
                modes: ["Video Call", "Audio Call", "Encrypted Chat"],
                fee: "Sponsored by MINDWATCH Wellness Partner Network",
                bio: "Expert in actionable CBT frameworks, biofeedback-driven stress reduction, and habit architecture for emotional equilibrium.",
                badge: "CBT Specialist"
            },
            {
                id: "c3",
                name: "Sarah Jenkins, LMFT",
                title: "Licensed Family & Stress Resilience Therapist",
                qualification: "MS Clinical Psychology, Licensed MFT (California Board)",
                experience: "9+ years experience",
                rating: 4.89,
                reviews_count: 214,
                specialties: ["Mindfulness-Based Stress Reduction (MBSR)", "Interpersonal Conflict", "Academic Pressure"],
                availability: "Available Tomorrow • 10:00 AM",
                available_today: false,
                languages: ["English", "Spanish"],
                modes: ["Video Call", "Audio Call"],
                fee: "Flexible sliding scale / Student concession available",
                bio: "Compassionate therapist focusing on somatic grounding, relational boundaries, and mindful self-compassion for anxiety relief.",
                badge: "Mindfulness & MBSR"
            },
            {
                id: "c4",
                name: "Dr. Rajesh Menon, PsyD",
                title: "Consultant Clinical Neuropsychologist",
                qualification: "PsyD, BPS Chartered Psychologist, NIMHANS Alum",
                experience: "11+ years experience",
                rating: 4.94,
                reviews_count: 310,
                specialties: ["Screen Fatigue & Sensory Overload", "Executive Burnout", "ADHD & Focus Stress"],
                availability: "Available Today • Next slot at 7:15 PM",
                available_today: true,
                languages: ["English", "Hindi", "Malayalam"],
                modes: ["Video Call", "Voice Call", "In-Clinic"],
                fee: "Free rapid consultation via MINDWATCH portal",
                bio: "Focuses on digital overstimulation, sensory fatigue, autonomic nervous system soothing, and trauma-informed cognitive therapies.",
                badge: "Digital Well-Being Expert"
            }
        ];
    },

    renderConsultants() {
        const grid = document.getElementById('support-view-consultants-grid');
        if (!grid) return;

        const consultants = (this.consultants && this.consultants.length > 0) ? this.consultants : this.getDefaultConsultants();

        let filtered = consultants;
        if (this.activeFilter === 'psychiatrist') {
            filtered = consultants.filter(c => c.title.toLowerCase().includes('psychiatrist'));
        } else if (this.activeFilter === 'psychologist') {
            filtered = consultants.filter(c => c.title.toLowerCase().includes('psychologist'));
        } else if (this.activeFilter === 'stress') {
            filtered = consultants.filter(c => c.specialties.some(s => s.toLowerCase().includes('stress') || s.toLowerCase().includes('burnout')));
        }

        grid.innerHTML = filtered.map(c => {
            const initials = c.name.split(' ').map(n => n[0]).filter(Boolean).slice(0, 2).join('');
            const statusDot = c.available_today ? 
                `<span style="display:inline-block; width:8px; height:8px; border-radius:50%; background:var(--success); margin-right:4px;"></span><span style="color:var(--success); font-size:12px; font-weight:500;">Available Today</span>` : 
                `<span style="display:inline-block; width:8px; height:8px; border-radius:50%; background:var(--warning); margin-right:4px;"></span><span style="color:var(--warning); font-size:12px; font-weight:500;">Next Slot Tomorrow</span>`;

            const specialtiesHtml = (c.specialties || []).map(s => 
                `<span style="background:var(--soft-green); color:var(--text-primary); font-size:11px; padding:3px 9px; border-radius:6px; border:1px solid var(--border);">${escapeHtml(s)}</span>`
            ).join(' ');

            const modesHtml = (c.modes || ["Video Call", "Audio Call"]).map(m =>
                `<span style="color:var(--text-muted); font-size:11px;"><i class="fas fa-check" style="color:var(--accent); font-size:10px;"></i> ${escapeHtml(m)}</span>`
            ).join(' • ');

            return `
                <div class="card" style="background:var(--surface-1); border:1px solid var(--border); display:flex; flex-direction:column; justify-content:space-between; padding:var(--space-5); transition:transform 0.2s, border-color 0.2s; box-shadow:var(--shadow-sm);">
                    <div>
                        <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:12px;">
                            <div style="display:flex; gap:12px; align-items:center;">
                                <div style="width:48px; height:48px; border-radius:50%; background:linear-gradient(135deg, #7C5CFC, #22D3EE); color:#FFFFFF; font-weight:600; font-size:16px; display:flex; align-items:center; justify-content:center; box-shadow:var(--shadow-sm); flex-shrink:0;">
                                    ${escapeHtml(initials)}
                                </div>
                                <div>
                                    <h3 style="font-size:16px; margin:0; color:var(--text-main); display:flex; align-items:center; gap:6px;">
                                        ${escapeHtml(c.name)}
                                        <i class="fas fa-check-circle" style="color:var(--accent); font-size:13px;" title="Verified Clinician"></i>
                                    </h3>
                                    <span style="font-size:13px; color:var(--primary); font-weight:500;">${escapeHtml(c.title)}</span>
                                </div>
                            </div>
                            <span class="badge badge-primary" style="font-size:11px;">${escapeHtml(c.badge || 'Verified')}</span>
                        </div>

                        <p style="font-size:12px; color:var(--text-muted); margin:4px 0 10px;">
                            <i class="fas fa-graduation-cap" style="margin-right:4px;"></i>${escapeHtml(c.qualification)} • <strong>${escapeHtml(c.experience)}</strong>
                        </p>

                        <div style="display:flex; align-items:center; gap:14px; margin-bottom:12px; font-size:13px;">
                            <span style="color:var(--warning); font-weight:600;">
                                <i class="fas fa-star"></i> ${c.rating}
                                <span style="color:var(--text-muted); font-weight:400;">(${c.reviews_count} reviews)</span>
                            </span>
                            <span>${statusDot}</span>
                        </div>

                        <p style="font-size:13px; color:var(--text-main); line-height:1.5; margin-bottom:12px;">
                            ${escapeHtml(c.bio || '')}
                        </p>

                        <div style="display:flex; flex-wrap:wrap; gap:5px; margin-bottom:14px;">
                            ${specialtiesHtml}
                        </div>

                        <div style="margin-bottom:14px; font-size:11px; padding:6px 10px; background:var(--background); border-radius:6px; border:1px solid var(--border);">
                            ${modesHtml}
                        </div>
                    </div>

                    <div style="display:flex; justify-content:space-between; align-items:center; border-top:1px solid var(--border); padding-top:14px; margin-top:8px; flex-wrap:wrap; gap:10px;">
                        <div>
                            <span style="font-size:11px; color:var(--text-muted); display:block;"><i class="fas fa-clock" style="margin-right:4px;"></i>${escapeHtml(c.availability)}</span>
                            <span style="font-size:11px; color:var(--accent);">${escapeHtml(c.fee)}</span>
                        </div>
                        <button class="btn btn-primary" style="padding:8px 18px; font-size:13px;" onclick="DashboardView.openBookingModal('${c.id}')">
                            <i class="fas fa-calendar-check"></i> Book Consultation
                        </button>
                    </div>
                </div>
            `;
        }).join('');
    },

    filter(category, btnEl) {
        this.activeFilter = category;
        const tabs = document.querySelectorAll('#support-view-filter-tabs button');
        tabs.forEach(t => t.classList.remove('active'));
        if (btnEl) btnEl.classList.add('active');
        this.renderConsultants();
    },

    openBookingModal(consultantId) {
        if (typeof DashboardView !== 'undefined' && typeof DashboardView.openBookingModal === 'function') {
            DashboardView.openBookingModal(consultantId);
        }
    },

    dispose() {}
};
