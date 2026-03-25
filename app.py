# -*- coding: utf-8 -*-
"""
Shukla Decorator - Production Flask Application
Contact: 9820976446, 9867742446
Email: shukla.decorator@gmail.com
Address: Sainath Society, R.No2/A, Indira Nagar, Jarimari, Andheri Road, Mumbai-400072
"""
import os, uuid, sqlite3
from datetime import datetime
from functools import wraps
from flask import (Flask, render_template, request, redirect,
                   url_for, session, flash, jsonify, g)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'shukla-prod-2025-xK9!mPqR#')

BASE_DIR      = os.path.dirname(os.path.abspath(__file__))
DATABASE      = os.path.join(BASE_DIR, 'shukla.db')
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
ALLOWED_EXT   = {'png', 'jpg', 'jpeg', 'webp'}
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed(fn):
    return '.' in fn and fn.rsplit('.', 1)[1].lower() in ALLOWED_EXT

# -- DB helpers --------------------------------------
def get_db():
    db = getattr(g, '_db', None)
    if db is None:
        db = g._db = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys = ON')
    return db

@app.teardown_appcontext
def close_db(e): 
    db = getattr(g, '_db', None)
    if db: db.close()

def qdb(sql, args=(), one=False):
    c = get_db().execute(sql, args); rv = c.fetchall(); c.close()
    return (rv[0] if rv else None) if one else rv

def xdb(sql, args=()):
    db = get_db(); db.execute(sql, args); db.commit()

def init_db():
    with app.app_context():
        db = get_db()
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                name       TEXT NOT NULL,
                email      TEXT NOT NULL UNIQUE,
                password   TEXT NOT NULL,
                phone      TEXT,
                city       TEXT,
                role       TEXT NOT NULL DEFAULT 'user',
                created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
            );
            CREATE TABLE IF NOT EXISTS enquiries (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id      INTEGER REFERENCES users(id),
                name         TEXT NOT NULL,
                phone        TEXT NOT NULL,
                email        TEXT,
                city         TEXT,
                room_type    TEXT,
                room_size    TEXT,
                design_type  TEXT,
                budget_range TEXT,
                message      TEXT,
                photo_path   TEXT,
                source       TEXT DEFAULT 'website',
                status       TEXT NOT NULL DEFAULT 'new',
                created_at   TEXT NOT NULL DEFAULT (datetime('now','localtime'))
            );
            CREATE TABLE IF NOT EXISTS reviews (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                name       TEXT NOT NULL,
                city       TEXT,
                rating     INTEGER NOT NULL DEFAULT 5,
                project    TEXT,
                message    TEXT NOT NULL,
                approved   INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
            );
            CREATE TABLE IF NOT EXISTS gallery_items (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT NOT NULL,
                category    TEXT NOT NULL,
                image_url   TEXT NOT NULL,
                description TEXT,
                active      INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS visitors (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                ip         TEXT,
                page       TEXT,
                referrer   TEXT,
                device     TEXT,
                city       TEXT,
                visited_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
            );
        """)

        # Admin
        if not db.execute("SELECT id FROM users WHERE role='admin'").fetchone():
            db.execute(
                "INSERT INTO users (name,email,password,phone,city,role) VALUES (?,?,?,?,?,?)",
                ("Admin Shukla","admin@shukladecorator.com",
                 generate_password_hash("Admin@1234"),"9820976446","Mumbai","admin"))

        # Reviews
        if not db.execute("SELECT id FROM reviews").fetchone():
            for r in [
                ("Ramesh Patil","Thane",5,"False Ceiling - Hall",
                 "Outstanding work! The LED false ceiling they installed in my living room is absolutely stunning. Very professional team, completed the work in just 3 days as promised. Highly recommended!",1),
                ("Priya Sharma","Mumbai",5,"POP Ceiling - Bedroom",
                 "Very satisfied with the bedroom POP ceiling work. Clean finish, beautiful floral border design around the perimeter. The team cleaned up after themselves too. 10/10!",1),
                ("Anil Desai","Pune",4,"Interior Design - 2BHK",
                 "Good quality interior work done for our 2BHK flat. Minor delay of one day but they communicated proactively. The final result exceeded expectations. Fair pricing too.",1),
                ("Kavita Mehta","Navi Mumbai",5,"Gypsum False Ceiling",
                 "The gypsum false ceiling in our living room looks like it came straight from a luxury hotel. Shukla Decorator understood exactly what we wanted and delivered perfectly!",1),
                ("Suresh Joshi","Kalyan",5,"LED Strip Ceiling",
                 "Amazing LED ceiling transformation in our master bedroom. The warm LED strip cove lighting creates such a cozy ambience at night. Worth every rupee spent!",1),
                ("Neha Kulkarni","Thane",5,"Modular Kitchen",
                 "They designed a beautiful modular kitchen for our newly purchased flat. Space utilisation is excellent, quality of materials is top class. Very happy with the result!",1),
            ]:
                db.execute("INSERT INTO reviews (name,city,rating,project,message,approved) VALUES (?,?,?,?,?,?)", r)

        # Gallery -- real Unsplash ceiling/interior photos
        if not db.execute("SELECT id FROM gallery_items").fetchone():
            items = [
                ("Luxury LED False Ceiling - Living Room","Living Room",
                 "https://images.unsplash.com/photo-1618221195710-dd6b41faaea6?w=600&h=400&fit=crop&q=80",
                 "Multi-level LED cove false ceiling -- Hilux ₹120-130/sft"),
                ("POP Cornice & Border Design","Living Room",
                 "https://images.unsplash.com/photo-1600566752355-35792bedcfea?w=600&h=400&fit=crop&q=80",
                 "Classic POP cornice work with decorative border -- ₹35-45/sft"),
                ("Gypsum False Ceiling - Bedroom","Bedroom",
                 "https://images.unsplash.com/photo-1631679706909-1844bbd07221?w=600&h=400&fit=crop&q=80",
                 "Clean multi-level gypsum ceiling with recessed lights -- ₹80-90/sft"),
                ("Modern Office Suspended Ceiling","Office",
                 "https://images.unsplash.com/photo-1497366811353-6870744d04b2?w=600&h=400&fit=crop&q=80",
                 "Commercial suspended ceiling -- ₹80-90/sft"),
                ("Luxury Coffer Ceiling - Hall","Living Room",
                 "https://images.unsplash.com/photo-1565814636199-ae8133055c1c?w=600&h=400&fit=crop&q=80",
                 "Grand layered coffer design with ambient lighting"),
                ("Wooden Plank False Ceiling","Dining Room",
                 "https://images.unsplash.com/photo-1583847268964-b28dc8f51f92?w=600&h=400&fit=crop&q=80",
                 "Warm walnut finish suspended plank ceiling -- ₹180-220/sft"),
                ("Minimalist White Gypsum Ceiling","Bedroom",
                 "https://images.unsplash.com/photo-1505693416388-ac5ce068fe85?w=600&h=400&fit=crop&q=80",
                 "Clean flat gypsum with hidden perimeter LED -- ₹80-90/sft"),
                ("Gypsum Wall Paneling + Ceiling","Living Room",
                 "https://images.unsplash.com/photo-1585771724684-38269d6639fd?w=600&h=400&fit=crop&q=80",
                 "Combined gypsum wall panel and false ceiling -- ₹70-85/sft wall"),
                ("Commercial Grid - Office","Office",
                 "https://images.unsplash.com/photo-1497366216548-37526070297c?w=600&h=400&fit=crop&q=80",
                 "Metal grid ceiling with recessed spotlights -- ₹80-90/sft"),
                ("POP Design - Dining Room","Dining Room",
                 "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?w=600&h=400&fit=crop&q=80",
                 "Traditional POP border and centre piece design -- ₹35-45/sft"),
                ("Hilux Ceiling - Hall","Living Room",
                 "https://images.unsplash.com/photo-1615873968403-89e068629265?w=600&h=400&fit=crop&q=80",
                 "Premium Hilux false ceiling with LED backlight -- ₹120-130/sft"),
                ("Full Interior Transformation","Living Room",
                 "https://images.unsplash.com/photo-1600210492486-724fe5c67fb0?w=600&h=400&fit=crop&q=80",
                 "Complete ceiling + wall pop + interior makeover"),
            ]
            for i in items:
                db.execute("INSERT INTO gallery_items (title,category,image_url,description) VALUES (?,?,?,?)", i)

        db.commit()

# -- Decorators --------------------------------------
def login_required(f):
    @wraps(f)
    def w(*a,**k):
        if 'uid' not in session:
            flash('Please log in first.','warning'); return redirect(url_for('login'))
        return f(*a,**k)
    return w

def admin_required(f):
    @wraps(f)
    def w(*a,**k):
        if 'uid' not in session: return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash('Admin access only.','danger'); return redirect(url_for('dashboard'))
        return f(*a,**k)
    return w

# -- Visitor Tracking Helper ------------------------
def track_visit(page):
    try:
        ip  = request.headers.get('X-Forwarded-For', request.remote_addr or 'unknown')
        if ip and ',' in ip: ip = ip.split(',')[0].strip()
        ref = request.referrer or 'direct'
        ua  = request.user_agent.string or ''
        if 'Mobile' in ua or 'Android' in ua or 'iPhone' in ua:
            device = 'Mobile'
        elif 'Tablet' in ua or 'iPad' in ua:
            device = 'Tablet'
        else:
            device = 'Desktop'
        xdb("INSERT INTO visitors (ip,page,referrer,device) VALUES (?,?,?,?)",
            [ip[:60], page[:100], ref[:200], device])
    except:
        pass  # Never break the page due to tracking error

# -- Public routes -----------------------------------
@app.route('/')
def index():
    track_visit('Homepage')
    reviews = qdb("SELECT * FROM reviews WHERE approved=1 ORDER BY id DESC LIMIT 6")
    gallery = qdb("SELECT * FROM gallery_items WHERE active=1 ORDER BY id")
    # Real stats from actual business data
    business = {
        'years': 25, 'clients': 600, 'projects': 1500, 'cities': 50,
        'phone1': '9820976446', 'phone2': '9867742446',
        'email': 'shukla.decorator@gmail.com',
        'address': 'Sainath Society, R.No 2/A, Indira Nagar, Jarimari, Andheri Road, Mumbai-400072',
    }
    return render_template('index.html', reviews=reviews, gallery=gallery, business=business)

# -- SECRET ADMIN LOGIN -- URL is hidden, not shown anywhere on website --
# Only you know this URL: yoursite.com/sd-manage-9820
@app.route('/sd-manage-9820', methods=['GET','POST'])
def secret_login():
    if 'uid' in session and session.get('role') == 'admin':
        return redirect(url_for('admin_panel'))
    if request.method == 'POST':
        email = request.form.get('email','').strip().lower()
        pw    = request.form.get('password','')
        user  = qdb("SELECT * FROM users WHERE email=? AND role='admin'",[email],one=True)
        if user and check_password_hash(user['password'],pw):
            session.update({'uid':user['id'],'name':user['name'],
                            'role':user['role'],'email':user['email']})
            return redirect(url_for('admin_panel'))
        flash('Invalid credentials.','danger')
    return render_template('secret_login.html')

@app.route('/enquiry', methods=['POST'])
def submit_enquiry():
    name   = request.form.get('name','').strip()
    phone  = request.form.get('phone','').strip()
    email  = request.form.get('email','').strip()
    city   = request.form.get('city','').strip()
    rt     = request.form.get('room_type','')
    rs     = request.form.get('room_size','')
    dt     = request.form.get('design_type','')
    br     = request.form.get('budget_range','')
    msg    = request.form.get('message','').strip()
    src    = request.form.get('source','website')

    if not name or not phone:
        flash('Name and phone are required.','danger')
        return redirect(url_for('index')+'#contact-form')
    if len(phone) < 10:
        flash('Enter a valid 10-digit phone number.','danger')
        return redirect(url_for('index')+'#contact-form')

    photo_path = None
    photo = request.files.get('room_photo')
    if photo and photo.filename and allowed(photo.filename):
        fn = f"{uuid.uuid4().hex}_{secure_filename(photo.filename)}"
        photo.save(os.path.join(UPLOAD_FOLDER, fn))
        photo_path = f"uploads/{fn}"

    uid = session.get('uid')
    xdb("""INSERT INTO enquiries
           (user_id,name,phone,email,city,room_type,room_size,
            design_type,budget_range,message,photo_path,source)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        [uid,name,phone,email,city,rt,rs,dt,br,msg,photo_path,src])

    flash('✅ Enquiry submitted! Our team will call you within 2 hours.','success')
    return redirect(url_for('index')+'#contact-form')

@app.route('/review', methods=['POST'])
def submit_review():
    name    = request.form.get('name','').strip()
    city    = request.form.get('city','').strip()
    rating  = request.form.get('rating',5)
    project = request.form.get('project','').strip()
    message = request.form.get('message','').strip()
    if not name or not message:
        flash('Name and message are required.','danger')
        return redirect(url_for('index')+'#reviews')
    xdb("INSERT INTO reviews (name,city,rating,project,message) VALUES (?,?,?,?,?)",
        [name,city,int(rating),project,message])
    flash('Thank you! Your review will appear after verification.','success')
    return redirect(url_for('index')+'#reviews')

@app.route('/api/calculator', methods=['POST'])
def calculator_api():
    data = request.get_json() or {}
    room   = data.get('room_type','bedroom')
    size   = float(data.get('size',150))
    design = data.get('design_type','premium_false')

    mult = {'bedroom':1.0,'hall':1.2,'kitchen':0.85,
            'dining':0.9,'office':1.1,'full_home':1.5}.get(room,1.0)
    # Real rates from actual Shukla Decorator project bills
    # Sources: Lodhivali Panvel, Mahim West, Panchshela Kandivali, Kalpataru Sewri bills
    rates = {
        'wall_pop':        (35,  45),   # Wall Pop: ₹35-45/sft (actual bills)
        'gypsum_standard': (80,  90),   # Gypsum Ceiling: ₹80-85/sft (actual bills)
        'premium_false':   (85, 125),   # Gypsum Premium: ₹85-125/sft (Mahim, Lodhivali)
        'hilux_ceiling':   (120, 130),  # Hilux Ceiling: ₹120-130/sft (Kalpataru bill)
        'wall_paneling':   (70,  85),   # Wall Paneling: ₹70-85/sft (Kandivali bill)
        'luxury_led':      (150, 250),  # LED + Gypsum combo premium
    }
    lo,hi = rates.get(design,(80,90))
    return jsonify({
        'min': round(size*lo*mult),
        'max': round(size*hi*mult),
        'per_sqft_min': lo,
        'per_sqft_max': hi,
        'area': size,
    })

# -- Auth ---------------------------------------------
@app.route('/login', methods=['GET','POST'])
def login():
    # Redirect to homepage -- admin uses secret URL
    return redirect(url_for('index'))

@app.route('/register', methods=['GET','POST'])
def register():
    if 'uid' in session: return redirect(url_for('dashboard'))
    if request.method=='POST':
        name  = request.form.get('name','').strip()
        email = request.form.get('email','').strip().lower()
        phone = request.form.get('phone','').strip()
        city  = request.form.get('city','').strip()
        pw    = request.form.get('password','')
        cpw   = request.form.get('confirm_password','')
        if not all([name,email,phone,pw]):
            flash('All fields are required.','danger')
            return render_template('register.html')
        if pw!=cpw:
            flash('Passwords do not match.','danger')
            return render_template('register.html')
        if len(pw)<6:
            flash('Password must be at least 6 characters.','danger')
            return render_template('register.html')
        if qdb("SELECT id FROM users WHERE email=?",[email],one=True):
            flash('Email already registered.','warning')
            return redirect(url_for('login'))
        xdb("INSERT INTO users (name,email,password,phone,city) VALUES (?,?,?,?,?)",
            [name,email,generate_password_hash(pw),phone,city])
        flash('Account created! Please sign in.','success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# -- User Dashboard -----------------------------------
@app.route('/dashboard')
@login_required
def dashboard():
    uid  = session['uid']
    enqs = qdb("SELECT * FROM enquiries WHERE user_id=? ORDER BY created_at DESC",[uid])
    stats = {'total':len(enqs),
             'new':sum(1 for e in enqs if e['status']=='new'),
             'progress':sum(1 for e in enqs if e['status']=='in_progress'),
             'completed':sum(1 for e in enqs if e['status']=='completed')}
    return render_template('dashboard.html', enquiries=enqs, stats=stats)

@app.route('/dashboard/enquiry/<int:eid>/delete', methods=['POST'])
@login_required
def delete_enquiry(eid):
    uid = session['uid']
    enq = qdb("SELECT * FROM enquiries WHERE id=? AND user_id=?",[eid,uid],one=True)
    if enq and enq['status']=='new':
        xdb("DELETE FROM enquiries WHERE id=?",[eid])
        flash('Enquiry removed.','info')
    else:
        flash('Cannot remove this enquiry.','danger')
    return redirect(url_for('dashboard'))

# -- Admin ---------------------------------------------
@app.route('/admin')
@admin_required
def admin_panel():
    users    = qdb("SELECT * FROM users ORDER BY created_at DESC")
    enqs     = qdb("SELECT * FROM enquiries ORDER BY created_at DESC")
    reviews  = qdb("SELECT * FROM reviews ORDER BY created_at DESC")
    gallery  = qdb("SELECT * FROM gallery_items ORDER BY id")
    visitors = qdb("SELECT * FROM visitors ORDER BY visited_at DESC LIMIT 200")

    # Visitor stats
    total_visits   = qdb("SELECT COUNT(*) AS c FROM visitors")[0]['c']
    today_visits   = qdb("SELECT COUNT(*) AS c FROM visitors WHERE date(visited_at)=date('now')"  )[0]['c']
    week_visits    = qdb("SELECT COUNT(*) AS c FROM visitors WHERE visited_at >= date('now','-7 days')"  )[0]['c']
    month_visits   = qdb("SELECT COUNT(*) AS c FROM visitors WHERE visited_at >= date('now','-30 days')" )[0]['c']
    device_stats   = qdb("SELECT device, COUNT(*) AS cnt FROM visitors GROUP BY device ORDER BY cnt DESC")
    daily_visits   = qdb("""SELECT strftime('%d %b',visited_at) AS day,
                                      strftime('%Y-%m-%d',visited_at) AS dt,
                                      COUNT(*) AS cnt
                               FROM visitors WHERE visited_at >= date('now','-14 days')
                               GROUP BY dt ORDER BY dt""")

    stats = {
        'total_users':    len(users),
        'total_enquiries':len(enqs),
        'new_enquiries':  sum(1 for e in enqs if e['status']=='new'),
        'total_reviews':  len(reviews),
        'pending_reviews':sum(1 for r in reviews if not r['approved']),
        'total_visits':   total_visits,
        'today_visits':   today_visits,
        'week_visits':    week_visits,
        'month_visits':   month_visits,
    }
    monthly    = qdb("""SELECT strftime('%b',created_at) AS mon,
                               strftime('%Y-%m',created_at) AS ym, COUNT(*) AS cnt
                        FROM enquiries WHERE created_at >= date('now','-6 months')
                        GROUP BY ym ORDER BY ym""")
    statuses   = qdb("SELECT status, COUNT(*) AS cnt FROM enquiries GROUP BY status")
    room_types = qdb("""SELECT room_type, COUNT(*) AS cnt FROM enquiries
                          WHERE room_type!='' GROUP BY room_type ORDER BY cnt DESC""")
    sources    = qdb("SELECT source, COUNT(*) AS cnt FROM enquiries GROUP BY source")

    return render_template('admin.html',
        users=users, enquiries=enqs, reviews=reviews, gallery=gallery,
        visitors=visitors, stats=stats,
        monthly=[dict(r) for r in monthly],
        statuses=[dict(r) for r in statuses],
        room_types=[dict(r) for r in room_types],
        sources=[dict(r) for r in sources],
        device_stats=[dict(r) for r in device_stats],
        daily_visits=[dict(r) for r in daily_visits])

@app.route('/admin/enquiry/<int:eid>/status', methods=['POST'])
@admin_required
def update_enquiry(eid):
    s = request.form.get('status','new')
    if s in ('new','contacted','in_progress','completed','cancelled'):
        xdb("UPDATE enquiries SET status=? WHERE id=?",[s,eid])
        flash('Status updated.','success')
    return redirect(url_for('admin_panel')+'#enquiries')

@app.route('/admin/enquiry/<int:eid>/delete', methods=['POST'])
@admin_required
def admin_delete_enquiry(eid):
    xdb("DELETE FROM enquiries WHERE id=?",[eid])
    flash('Enquiry deleted.','info')
    return redirect(url_for('admin_panel')+'#enquiries')

@app.route('/admin/review/<int:rid>/approve', methods=['POST'])
@admin_required
def approve_review(rid):
    xdb("UPDATE reviews SET approved=1 WHERE id=?",[rid])
    flash('Review approved.','success')
    return redirect(url_for('admin_panel')+'#reviews')

@app.route('/admin/review/<int:rid>/delete', methods=['POST'])
@admin_required
def delete_review(rid):
    xdb("DELETE FROM reviews WHERE id=?",[rid])
    flash('Review deleted.','info')
    return redirect(url_for('admin_panel')+'#reviews')

@app.route('/admin/user/<int:uid>/delete', methods=['POST'])
@admin_required
def delete_user(uid):
    if uid==session['uid']:
        flash('Cannot delete your own account.','danger')
    else:
        xdb("DELETE FROM enquiries WHERE user_id=?",[uid])
        xdb("DELETE FROM users WHERE id=?",[uid])
        flash('User deleted.','info')
    return redirect(url_for('admin_panel')+'#users')

@app.route('/admin/gallery/toggle/<int:gid>', methods=['POST'])
@admin_required
def toggle_gallery(gid):
    item = qdb("SELECT active FROM gallery_items WHERE id=?",[gid],one=True)
    if item:
        xdb("UPDATE gallery_items SET active=? WHERE id=?",
            [0 if item['active'] else 1, gid])
        flash('Gallery item updated.','success')
    return redirect(url_for('admin_panel')+'#gallery')

if __name__=='__main__':
    init_db()
    port = int(os.environ.get('PORT',5000))
    app.run(debug=False, host='0.0.0.0', port=port)

init_db()
