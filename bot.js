const { Client, LocalAuth } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');
const fs = require('fs');
const MY_NUMBER = '201211071097@c.us';
const client = new Client({
  authStrategy: new LocalAuth(),
  puppeteer: {
    headless: true,
    executablePath: '/data/data/com.termux/files/usr/bin/chromium-browser',
    args: ['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage']
  }
});
client.on('qr', qr => {
  console.log('اعمل سكان للـ QR ده:');
  qrcode.generate(qr, {small:true});
});
client.on('ready', () => console.log('✅ البوت اشتغل يا SAMER 007'));
let orders = {};
client.on('message', async msg => {
  if(msg.fromMe) return;
  let text = msg.body.trim();
  let from = msg.from;
  if(text === 'اطلب تحقيق' || text.toLowerCase() === 'hi' || text === 'السلام عليكم'){
    msg.reply(`أهلا بيك في SAMER 007 🕵️\nالشغل مفتوح\nاختار الخدمة:\n1 - فحص سريع 50ج\n2 - تحقيق كامل 200ج\n3 - حماية حسابك 100ج\nابعت رقم 1 او 2 او 3`);
    return;
  }
  if(text === '1' || text === '2' || text === '3'){
    let service = text==='1' ? 'فحص سريع 50ج' : text==='2' ? 'تحقيق كامل 200ج' : 'حماية حسابك 100ج';
    orders[from] = service;
    msg.reply(`تمام اخترت ${service} ✅\nدلوقتي ابعت:\n- لينك الحساب / اللينك المشبوه\n- ايه اللي حصل معاك؟\n- اسمك`);
    return;
  }
  if(orders[from]){
    let order = `🔔 أوردر جديد SAMER 007\nمن: ${from}\nخدمة: ${orders[from]}\nتفاصيل: ${text}\n`;
    fs.appendFileSync('orders.txt', order + '\n---\n');
    msg.reply(`تم استلام طلبك ✅\nخدمة: ${orders[from]}\nسامر هيتواصل معاك قريب.`);
    client.sendMessage(MY_NUMBER, order);
    delete orders[from];
    return;
  }
  msg.reply(`ابعت (اطلب تحقيق) عشان ابدأ معاك 🕵️`);
});
client.initialize();
