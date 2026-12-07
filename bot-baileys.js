const { default: makeWASocket, useMultiFileAuthState, DisconnectReason } = require('@whiskeysockets/baileys');
const qrcode = require('qrcode-terminal');
const fs = require('fs');
const pino = require('pino');
const MY_NUMBER = '201211071097@s.whatsapp.net';

async function start(){
  const { state, saveCreds } = await useMultiFileAuthState('auth');
  const sock = makeWASocket({
    auth: state,
    logger: pino({level:'silent'}),
    browser: ['SAMER 007','Chrome','1.0']
  });
  sock.ev.on('creds.update', saveCreds);
  sock.ev.on('connection.update', (u)=>{
    const { connection, lastDisconnect, qr } = u;
    if(qr){ console.log('اعمل سكان للـ QR ده:'); qrcode.generate(qr,{small:true}); }
    if(connection==='open') console.log('✅ البوت اشتغل يا SAMER 007');
    if(connection==='close'){
      let code = lastDisconnect?.error?.output?.statusCode;
      if(code !== DisconnectReason.loggedOut) start();
      else console.log('اتعملك logout، امسح فولدر auth وشغل تاني');
    }
  });
  let orders = {};
  sock.ev.on('messages.upsert', async ({messages})=>{
    let m = messages[0];
    if(!m.message || m.key.fromMe) return;
    let from = m.key.remoteJid;
    let text = m.message.conversation || m.message.extendedTextMessage?.text || '';
    text = text.trim();
    console.log('وصل:', from, text);
    let reply = async (t)=> await sock.sendMessage(from,{text:t});
    if(text==='اطلب تحقيق' || text.toLowerCase()==='hi' || text==='السلام عليكم'){
      await reply(`أهلا بيك في SAMER 007 🕵️\nالشغل مفتوح\nاختار الخدمة:\n1 - فحص سريع 50ج\n2 - تحقيق كامل 200ج\n3 - حماية حسابك 100ج\nابعت رقم 1 او 2 او 3`);
      return;
    }
    if(text==='1' || text==='2' || text==='3'){
      let service = text==='1' ? 'فحص سريع 50ج' : text==='2' ? 'تحقيق كامل 200ج' : 'حماية حسابك 100ج';
      orders[from]=service;
      await reply(`تمام اخترت ${service} ✅\nدلوقتي ابعت:\n- لينك الحساب / اللينك المشبوه\n- ايه اللي حصل معاك؟\n- اسمك`);
      return;
    }
    if(orders[from]){
      let order = `🔔 أوردر جديد SAMER 007\nمن: ${from}\nخدمة: ${orders[from]}\nتفاصيل: ${text}\n`;
      fs.appendFileSync('orders.txt', order+'\n---\n');
      await reply(`تم استلام طلبك ✅\nخدمة: ${orders[from]}\nسامر هيتواصل معاك قريب.`);
      await sock.sendMessage(MY_NUMBER,{text:order});
      delete orders[from];
      return;
    }
    await reply(`ابعت (اطلب تحقيق) عشان ابدأ معاك 🕵️`);
  });
}
start();
